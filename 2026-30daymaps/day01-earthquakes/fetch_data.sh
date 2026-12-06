#!/bin/sh
# Download the earthquake and tsunami data into data/.
set -e
mkdir -p data/usgs data/slab2

Q="https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&minlatitude=-5&maxlatitude=27&minlongitude=111&maxlongitude=132&minmagnitude=4.5&orderby=time-asc"
# one file per decade keeps each request under the 20,000-row limit
for p in 1976:1986-01-01 1986:1996-01-01 1996:2006-01-01 2006:2016-01-01 2016:2026-12-07; do
  y=${p%%:*}; end=${p#*:}
  curl -fsS "$Q&starttime=$y-01-01&endtime=$end" -o data/usgs/q$y.csv
done

curl -fsS "https://www.ngdc.noaa.gov/hazel/hazard-service/api/v1/tsunamis/runups?minLatitude=-2&maxLatitude=24&minLongitude=114&maxLongitude=130" -o data/runups.json

echo "Now download the Slab2 depth contours by hand (see README) into data/slab2/."
