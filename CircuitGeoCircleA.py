import requests
import json
import os
import sys
import csv
import svgwrite
import math
import geojson
import time
from geopy.distance import great_circle

circuitsdata = []
resp = requests.Response
maxdifa = -1

def readjsonfile(circuitname):
    totalcoords = []
    def coordinates_to_array(dat1, dat2):
        totalcoords = []
        res1 = dat1["results"]
        for item in res1:
            alt = item["elevation"]
            location = item["location"]
            lon = location["lng"]
            lat = location["lat"]
            coord = [lon, lat, alt]
            totalcoords.append(coord)
        if dat2 is not None:
            res2 = dat2["results"]
            for item in res2:
                alt = item["elevation"]
                location = item["location"]
                lon = location["lng"]
                lat = location["lat"]
                coord = [lon, lat, alt]
                totalcoords.append(coord)
        return totalcoords
    file1str = "Data/" + circuitname + "-1.json"
    file2str = "Data/" + circuitname + "-2.json"
    if os.path.exists(file1str):
        with open(file1str, 'r') as file1:
            data1 = json.load(file1)
            if os.path.exists(file2str):
                with open(file2str, 'r') as file2:
                    data2 = json.load(file2)
            else:
                data2 = None
            totalcoords = coordinates_to_array(data1, data2)
    return totalcoords
    
def readjsondata(dat1, dat2, sfindex):
    totalcoords = []
    def coordinates_to_array(dat1, dat2):
        totalcoords = []
        res1 = dat1["results"]
        for item in res1:
            alt = item["elevation"]
            location = item["location"]
            lon = location["lng"]
            lat = location["lat"]
            coord = [lon, lat, alt]
            totalcoords.append(coord)
        if dat2 is not None:
            res2 = dat2["results"]
            for item in res2:
                alt = item["elevation"]
                location = item["location"]
                lon = location["lng"]
                lat = location["lat"]
                coord = [lon, lat, alt]
                totalcoords.append(coord)
        return totalcoords
    totalcoords = coordinates_to_array(data1, data2)
    totalcoords = totalcoords[sfindex:] + totalcoords[:sfindex]
    return totalcoords
    
def lookupsf(circuitname):
    ind1 = -1
    ind2 = -1
    ind3 = -1
    with open("GeoJSON/" + circuitname + "s.geojson", 'r') as file:
        geojson_data = geojson.load(file)
    features = geojson_data['features']
    for feature in features:
        geometry = feature["geometry"]
        properties = feature['properties']
        if geometry['type'] == 'Point' and properties['f1'] == "startfinish":
            coordinates = geometry["coordinates"]
            lat1, lon1 = coordinates
            coord1 = (lon1, lat1)
        if geometry['type'] == 'Point' and properties['f1'] == "sector1":
            coordinates = geometry["coordinates"]
            lat2, lon2 = coordinates
            coord2 = (lon2, lat2)
        if geometry['type'] == 'Point' and properties['f1'] == "sector2":
            coordinates = geometry["coordinates"]
            lat3, lon3 = coordinates
            coord3 = (lon3, lat3)
    print(coord1, coord2, coord3)
    maxd1 = math.inf
    maxd2 = math.inf
    maxd3 = math.inf
    for feature in features:
        geometry = feature["geometry"]
        properties = feature['properties']
        if geometry['type'] == 'LineString':
            coordinates = geometry["coordinates"]
            coords = [coordinates]
            for linestring in coords:
                for i in range(len(linestring)):
                    lat, lon = linestring[i]
                    linecoord = (lon, lat)
                    d1 = great_circle(coord1, linecoord).km
                    if d1 < maxd1:
                        maxd1 = d1
                        ind1 = i
                    d2 = great_circle(coord2, linecoord).km
                    if d2 < maxd2:
                        maxd2 = d2
                        ind2 = i
                    d3 = great_circle(coord3, linecoord).km
                    if d3 < maxd3:
                        maxd3 = d3
                        ind3 = i 
    return [ind1, ind2, ind3]
       
def max_dif_altitude():
    maxdifa = -1
    for i in range(len(circuitsdata)):
        mina = math.inf
        maxa = -math.inf
        gcircle = 0.0
        jsonfile = circuitsdata[i][1]
        coordinates = readjsonfile(jsonfile)
        for j in range(len(coordinates)):
            lat, lon, alt = coordinates[j]
            if alt > maxa:
                maxa = alt
            if alt < mina:
                mina = alt
        difa = maxa - mina
        if difa > maxdifa:
            maxdifa = difa
    for i in range(len(circuitsdata)):
        gcircle = 0.0
        jsonfile = circuitsdata[i][1]
        coords = readjsonfile(jsonfile)
        for j in range(len(coords) - 1):
            lat1, lon1, alt1 = coords[j]
            lat2, lon2, alt2 = coords[j + 1]
            coord1 = (lon1, lat1)
            coord2 = (lon2, lat2)
            d = great_circle(coord1, coord2).km
            gcircle += d
        lat1, lon1, alt1 = coords[len(coords) - 1]    
        lat2, lon2, alt2 = coords[0]
        coord1 = (lon1, lat1)
        coord2 = (lon2, lat2)
        d = great_circle(coord1, coord2).km
        gcircle += d
    print("maxdifa", maxdifa)
    return maxdifa

def path_to_svg(circuitname, coords, maxdifa):
    mina = math.inf
    maxa = -math.inf
    maxal = -1
    minal = -1
    for i in range(len(coords)):
        lat, lon, alt = coords[i]
        if alt > maxa:
            maxa = alt
        if alt < mina:
            mina = alt
    dy = maxdifa - (maxa - mina)
    lscale = 100
    ascale = 0.5
    gcircle = 0.0
    sl0 = 150.0
    sl = sl0
    for i in range(len(coords) - 1):
        lat1, lon1, alt1 = coords[i]
        lat2, lon2, alt2 = coords[i + 1]
        coord1 = (lon1, lat1)
        coord2 = (lon2, lat2)
        d = great_circle(coord1, coord2).km
        gcircle += d
        sd = d * lscale
        sl += sd
        a1 = (maxa - alt1 + dy) * ascale
        a2 = (maxa - alt2 + dy) * ascale
        if alt2 == maxa:
            maxal = sl
        if alt2 == mina:
            minal = sl  
        if i == 0:
            path_data = f"M {sl0} {a1}"
            path_data += f" L {sl} {a2}"
        else:
            path_data += f" L {sl} {a2}"
    lat1, lon1, alt1 = coords[len(coords) - 1]    
    lat2, lon2, alt2 = coords[0]
    coord1 = (lon1, lat1)
    coord2 = (lon2, lat2)
    d = great_circle(coord1, coord2).km
    gcircle += d
    sd = d * lscale
    sl += sd
    a2 = (maxa - alt2 + dy) * ascale
    if alt2 == maxa:
        maxal = sl
    if alt2 == mina:
        minal = sl  
    path_data += f" L {sl} {a2}"
    dwg = svgwrite.Drawing('SVG/' + circuitname + "A.svg", size=(f'950px', '20px'))
    path = dwg.path(d=path_data, fill="none", stroke='#00aa00', stroke_width=10)
    dwg.add(path)
    maxa = round(maxa)
    if maxa >= 1000:
        altx = 20
    elif maxa >= 100:
        altx = 40
    else:
        altx = 60
    mina = round(mina)
    if mina >= 1000:
         altx = 20
    elif mina >= 100:
        altx = 40
    else:
        altx = 60
    altx -= 30
    points = [(altx - 20, 0), (altx + 20, 0), (altx + 0, -40)]
    points = [(altx - 20, 20), (altx + 20, 20), (altx + 0, 60)]
    high = dwg.circle(center=(maxal, 0), r=10, fill='red', stroke='none')
    dwg.add(high)
    dwg.save()
    return [gcircle]
   
def readgeojsonfile(circuitname, min, max):
    index = 0
    selectioncoords = []
    with open("GeoJSON/" + circuitname + "s.geojson", 'r') as file:
        geojson_data = geojson.load(file)
    features = geojson_data['features']
    print("Count features", len(features))
    for feature in features:
        geometry = feature["geometry"]
        properties = feature['properties']
        if geometry['type'] == 'LineString':
            coordinates = geometry["coordinates"]
            coords = [coordinates]
            for linestring in coords:
               print(circuitname, "len", len(linestring))
               for point in linestring:
                    x, y = point
                    if index >= min and index < max:
                        selectioncoords.append([x, y])
                    index += 1
    return selectioncoords 
    
def lookuphighs(selectedcoords):
    url = "https://api.opentopodata.org/v1/srtm30m"
    locsstr = ""
    for q in selectedcoords:
        longtitude = str(float(q[0]))
        latitude = str(float(q[1]))
        locsstr += latitude + "," + longtitude + "|"
    data = {
     "locations": locsstr,
     "interpolation": "cubic",
    }
    response = requests.post(url, json=data)
    print(data)
    return response

if __name__ == "__main__":
    if sys.platform[0] == 'l':
        path = '/home/jan/git/Racen'
    if sys.platform[0] == 'w':
        path = "C:/Users/janbo/OneDrive/Documents/GitHub/Racen"
    os.chdir(path)
    file_to_open = "Data/Circuits2027.csv"
    with open(file_to_open, 'r') as file:
        csvreader = csv.reader(file, delimiter = ';')
        count = 0
        for row in csvreader:
            circuitsdata.append(row)
            count += 1
    maxdifa = max_dif_altitude()
    for i in range(len(circuitsdata)):
        circuitname = circuitsdata[i][1]
        if circuitname == "us-2023":
        #if True:
            data1 = None
            data2 = None
            selectedcoords = readgeojsonfile(circuitname, 0, 100)
            print("len selected coords", len(selectedcoords))
            resp = lookuphighs(selectedcoords)
            print('Response HTTP Status Code: {status_code}'.format(status_code=resp.status_code))
            if resp.status_code == 200:
                highslows = resp.content
                data1 = json.loads(highslows.decode('utf-8'))
                time.sleep(2.0)
                selectedcoords = readgeojsonfile(circuitname, 100, 200)
                if len(selectedcoords) > 0:
                    resp = lookuphighs(selectedcoords)
                    print('Response HTTP Status Code: {status_code}'.format(status_code=resp.status_code))
                    if resp.status_code == 200:
                        highslows = resp.content
                        data2 = json.loads(highslows.decode('utf-8'))
            [ind1, ind2, ind3] = lookupsf(circuitname)
            print("startsf", ind1, "sector2", ind2, "sector3", ind3)
            coordinates = readjsondata(data1, data2, ind1)
            if ind1<ind2 and ind2<ind3 and ind1<ind3:
                coordinates.reverse()
            if ind1<ind3 and ind3<ind2 and ind1<ind2:
                coordinates.reverse()
            if ind2<ind1 and ind2<ind3 and ind1<ind3:
                coordinates.reverse()
            if ind2<ind3 and ind3<ind1 and ind2<ind1:
                coordinates.reverse()
            if ind3<ind2 and ind2<ind1 and ind3<ind1:
                coordinates.reverse()
            if ind3<ind1 and ind1<ind2 and ind3<ind2:    
                coordinates.reverse()
            try:
                [gcircle] = path_to_svg(circuitname, coordinates, maxdifa)
                print(f'{circuitsdata[i][0]}, {circuitsdata[i][1]}, len coordinates, {len(coordinates)}, gcircle, {gcircle:.3f}')
            except Exception as e:
                print(f"Error calculating path length: {e}")

key = input("Wait")
