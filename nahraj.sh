#!/bin/zsh
# Transporter wrapper pro Nordia Press (účet jiujirka@seznam.cz, provider JiriVolf105181411221).
# Heslo v Klíčence: služba volf-itms-jiujirka.
#   ./nahraj.sh verify|upload [VENDOR_ID...]   výsledek v logy/<režim>.tsv a logy/<režim>/<VENDOR_ID>.log
#   ./nahraj.sh status [VENDOR_ID...]          logy/status.xml
set -u
setopt null_glob

B=${BALICKY:-balicky}
L=${LOGY:-logy}
cd "${0:A:h}"

T=/Applications/Transporter.app/Contents/itms/bin/iTMSTransporter
PROVIDER=JiriVolf105181411221
uzivatel=jiujirka@seznam.cz
heslo=$(security find-generic-password -s volf-itms-jiujirka -w 2>/dev/null)
[[ -n "$heslo" ]] || {
  echo 'Chybí heslo v Klíčence: security add-generic-password -U -s volf-itms-jiujirka -a jiujirka@seznam.cz -w'
  exit 1
}

rezim="${1:-}"
shift 2>/dev/null || true
mkdir -p "$L"

if [[ "$rezim" == status ]]; then
  if (( $# )); then
    ids=${(j:,:)@}
  else
    baliky=("$B"/*.itmsp)
    if (( ! ${#baliky} )); then
      echo "Žádné balíčky v $B/"
      exit 1
    fi
    ids=$(printf '%s\n' "${baliky[@]:t:r}" | paste -sd, -)
  fi
  "$T" -m status -u "$uzivatel" -p "$heslo" -itc_provider "$PROVIDER" -vendor_ids "$ids" -outputFormat xml -v off >"$L/status.xml" 2>"$L/status.err"
  exit
fi

[[ "$rezim" == verify || "$rezim" == upload ]] || {
  echo "Použití: $0 verify|upload|status [VENDOR_ID...]"
  exit 1
}

mkdir -p "$L/$rezim"
souhrn="$L/$rezim.tsv"
touch "$souhrn"

if (( $# )); then
  baliky=(${@/%/.itmsp})
  baliky=(${baliky/#/$B/})
else
  baliky=("$B"/*.itmsp)
fi

if (( ! ${#baliky} )); then
  echo "Žádné balíčky ke zpracování v $B/"
  exit 0
fi

jeden() {
  local b=$1 vid=${${1:t}%.itmsp}
  if [[ "$rezim" == upload ]] && grep -q "^${vid}	OK" "$souhrn"; then
    return
  fi
  # Knihy ve frontě GitHub Actions (gh-upload) se lokálně nenahrávají (12. 12. 2026).
  if [[ "$rezim" == upload ]] && grep -q "	${vid}	" ../4.5-automatize-nahravani-knih/fronta-expanze-lp.tsv 2>/dev/null; then
    echo "PRESKOCENO  $vid (ve frontě gh-upload, nahrává GitHub Actions)"
    return
  fi
  if "$T" -m "$rezim" -f "$b" -u "$uzivatel" -p "$heslo" -itc_provider "$PROVIDER" -v informational >"$L/$rezim/$vid.log" 2>&1; then
    s=OK
  else
    s=CHYBA
  fi
  printf '%s\t%s\t%s\n' "$vid" "$s" "$(date '+%F %T')" >>"$souhrn"
  echo "$s  $vid"
}

# Přísný limit: maximálně 2 souběžné instance Transporteru (nikdy >2).
PARALEL=${PARALEL:-2}
(( PARALEL > 2 )) && PARALEL=2
(( PARALEL < 1 )) && PARALEL=1

zmodload zsh/parameter
for b in "${baliky[@]}"; do
  while (( ${#jobstates} >= PARALEL )); do
    sleep 1
  done
  jeden "$b" &
done
wait

echo "$rezim: OK $(grep -c '	OK' "$souhrn"), CHYBA $(grep -c '	CHYBA' "$souhrn") (celkem v $souhrn)"
