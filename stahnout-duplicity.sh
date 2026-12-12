#!/bin/zsh
# Stažení duplicit z prodeje na jiujirka (otázka 23, uživatel 10. 12. 2026: „duplicitní knihy absolutně nesmí být,
# stáhnout z jiujirka okamžitě“). Stejné dílo ve stejném jazyce je i na jiujirka2, tam zůstává.
# Bere aktuální metadata od Apple (lookupMetadata), všem územím nastaví cleared_for_sale=false a nahraje jen metadata.xml.
#   ./stahnout-duplicity.sh VENDOR_ID...      výstup logy/duplicity-1211/ (lookup = předchozí stav, balicky, upload.tsv)
# Nejvýš 2 Transportery najednou.
set -u
cd "${0:A:h}"
T=/Applications/Transporter.app/Contents/itms/bin/iTMSTransporter
email=jiujirka@seznam.cz; provider=JiriVolf105181411221
heslo=$(security find-generic-password -s volf-itms-jiujirka -w 2>/dev/null)
[[ -n "$heslo" ]] || { echo "Chybí heslo v Klíčence"; exit 1; }
D=logy/duplicity-1211; mkdir -p $D/lookup $D/balicky $D/upload
(( $# )) || { echo "Použití: $0 VENDOR_ID..."; exit 1; }
zmodload zsh/parameter
lookup() {
  local v=$1
  [[ -s $D/lookup/$v.itmsp/metadata.xml ]] && return
  "$T" -m lookupMetadata -u $email -p "$heslo" -itc_provider $provider -vendor_id $v -destination $D/lookup -v off >$D/lookup/$v.log 2>&1 || echo "CHYBA lookup $v"
}
for v in "$@"; do
  while (( ${#jobstates} >= 2 )); do sleep 1; done
  lookup $v &
done
wait
python3 - $D "$@" <<'PY'
import sys
from pathlib import Path
d = Path(sys.argv[1])
for v in sys.argv[2:]:
    f = d / "lookup" / f"{v}.itmsp" / "metadata.xml"
    if not f.exists():
        print(f"CHYBA {v}: lookup bez metadata.xml"); continue
    x = f.read_text(encoding="utf-8")
    n_true = x.count("<cleared_for_sale>true</cleared_for_sale>")
    nove = x.replace("<cleared_for_sale>true</cleared_for_sale>", "<cleared_for_sale>false</cleared_for_sale>")
    cil = d / "balicky" / f"{v}.itmsp"
    cil.mkdir(exist_ok=True)
    (cil / "metadata.xml").write_text(nove, encoding="utf-8")
    print(f"{v}: území v prodeji {n_true} → 0")
PY
nahraj() {
  local v=$1 s
  grep -q "^$v	OK" $D/upload.tsv 2>/dev/null && return
  [[ -s $D/balicky/$v.itmsp/metadata.xml ]] || return
  "$T" -m upload -f $D/balicky/$v.itmsp -u $email -p "$heslo" -itc_provider $provider -v informational >$D/upload/$v.log 2>&1 && s=OK || s=CHYBA
  printf '%s\t%s\t%s\n' $v $s "$(date '+%F %T')" >>$D/upload.tsv
  echo "$s  $v"
}
for v in "$@"; do
  while (( ${#jobstates} >= 2 )); do sleep 1; done
  nahraj $v &
done
wait
echo "OK $(grep -c '	OK' $D/upload.tsv), CHYBA $(grep -c '	CHYBA' $D/upload.tsv) (celkem v $D/upload.tsv)"
