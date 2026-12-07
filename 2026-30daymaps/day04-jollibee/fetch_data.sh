#!/bin/sh
# Province and town shapes (PSA PSGC, via faeldon/philippines-json-maps) and the Archivo font.
set -e
mkdir -p data/fonts
curl -sL -o data/geojson.zip https://github.com/faeldon/philippines-json-maps/releases/latest/download/geojson-medres.zip
unzip -qo data/geojson.zip -d data && rm data/geojson.zip
for w in 400 700; do
  url=$(curl -s "https://fonts.googleapis.com/css2?family=Archivo:wght@$w" -A "Mozilla/4.0" | grep -o 'https://[^)]*\.ttf')
  curl -sL -o data/fonts/Archivo-$w.ttf "$url"
done
