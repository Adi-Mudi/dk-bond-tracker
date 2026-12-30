#!/usr/bin/env bash
# The architecture model is sound, and its pictures are the ones it draws today. Needs Java 21.
# Usage: config/scripts/check_drawings.sh          compare; exit 1 when the model is broken or a picture is old
#        config/scripts/check_drawings.sh write    draw the pictures again after a change of the model
set -euo pipefail
cd "$(dirname "$0")/../.."
MODEL="$PWD/design/architecture"; STORE="${DKBT_TOOLS:-$HOME/.cache/dkbt-tools}"
STRUCTURIZR=2026.10.26; PLANTUML=1.2026.10
mkdir -p "$STORE"; OUT="$(mktemp -d "$STORE/draw.XXXX")"; trap 'rm -rf "$OUT"' EXIT

fetch() {   # FILE URL SHA256: loaded once, its checksum is compared before every use
  if ! echo "$3  $STORE/$1" | sha256sum --quiet -c - >/dev/null 2>&1; then
    curl -fsSL --retry 3 --max-time 300 -o "$STORE/$1" "$2"
    echo "$3  $STORE/$1" | sha256sum --quiet -c - || { echo "$1: not the recorded file, not used"; exit 1; }
  fi
}
fetch "structurizr-$STRUCTURIZR.war" "https://download.structurizr.com/structurizr-$STRUCTURIZR.war" \
  495443517dc2186087c32c2eb6d762a9a265c8deabe509b072d49bea8d3049a4
fetch "plantuml-asl-$PLANTUML.jar" "https://github.com/plantuml/plantuml/releases/download/v$PLANTUML/plantuml-asl-$PLANTUML.jar" \
  254b90414f67394feabf6f8a3ca25dc93e5184075f19e1edfa62a659b7022ad0

# The makers signed the drawing program: their key stands in config/settings/security/plantuml-key.asc
curl -fsSL --retry 3 --max-time 60 -o "$OUT/jar.asc" "https://github.com/plantuml/plantuml/releases/download/v$PLANTUML/plantuml-asl-$PLANTUML.jar.asc"
gpg --homedir "$OUT" --batch --quiet --dearmor --output "$OUT/makers.gpg" config/settings/security/plantuml-key.asc
gpgv --quiet --keyring "$OUT/makers.gpg" "$OUT/jar.asc" "$STORE/plantuml-asl-$PLANTUML.jar" 2> "$OUT/log" || { cat "$OUT/log"; echo "PlantUML: not signed by its makers"; exit 1; }

# Structurizr reads decisions only as Markdown; ours are JSON records. A copy of the model gets them in that form.
cp -r "$MODEL" "$OUT/model"
for record in "$MODEL"/adr/[0-9]*.json; do
  python3 -B tools/records/record_text.py show "$record" > "$OUT/model/adr/$(basename "$record" .json).md"
done
rm "$OUT"/model/adr/README.md "$OUT"/model/adr/*.json "$OUT"/model/adr/*.py

model() { java -jar "$STORE/structurizr-$STRUCTURIZR.war" "$@" > "$OUT/log" 2>&1 || { grep -v '^\s*at ' "$OUT/log" | tail -20; echo "the model is broken: $*"; exit 1; }; }
for file in workspace dynamic-views; do
  model validate -workspace "$OUT/model/$file.dsl"
  model inspect -workspace "$OUT/model/$file.dsl" -severity error,warning
done
model export -workspace "$OUT/model/dynamic-views.dsl" -format plantuml/c4plantuml -output "$OUT"
java -Djava.awt.headless=true -jar "$STORE/plantuml-asl-$PLANTUML.jar" -tsvg -Playout=smetana "$OUT"/*.puml

# Each computer has other fonts, so words get another width and boxes another place. Compared is what a picture says:
# its words in order, the colours, the kinds of shapes and the drawing text that PlantUML keeps inside the file.
meant() {
  python3 -I - "$1" <<'PY'
import re, sys
raw = open(sys.argv[1], encoding="utf-8").read()
kept = re.findall(r"<\?plantuml-src .*?\?>", raw, re.S)
print("no drawing text inside" if not kept else kept[0])
print(" ".join(" ".join(re.findall(r"<text[^>]*>([^<]*)</text>", raw)).split()))
print(sorted(set(re.findall(r"#[0-9A-Fa-f]{3,8}\b", re.sub(r"base64,[^\"]*|<\?.*?\?>", "", raw, flags=re.S)))))
print(sorted(re.findall(r"<(rect|image|polygon|ellipse)\b", raw)), sorted(re.findall(r"<!--(.*?)-->", raw)))
PY
}

old=0; count=0
for drawn in "$OUT"/structurizr-*.svg; do
  view="$(basename "$drawn" .svg)"; count=$((count + 1))
  name="$(sed -E 's/^structurizr-//; s/([a-z])([A-Z])/\1-\2/g; s/ABond/A-Bond/' <<< "$view" | tr '[:upper:]' '[:lower:]')"
  if [ "${1:-}" = write ]; then cp "$drawn" "$MODEL/$name.svg"
  elif ! diff -q <(meant "$drawn") <(meant "$MODEL/$name.svg") >/dev/null; then echo "$name.svg is not what the model draws: run config/scripts/check_drawings.sh write"; old=$((old + 1)); fi
done
[ "$count" -gt 0 ] || { echo "no picture was drawn"; exit 1; }
echo "drawings: $count pictures, $old old"
[ "$old" = 0 ]
