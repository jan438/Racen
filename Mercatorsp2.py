import sys
import math
from xml.dom.minidom import parse as parseXml, parseString
import os
import csv
import json
import gpxpy
import gpxpy.gpx
import io
from enum import Enum
from geopy.distance import great_circle

sec1color = "#db4a25"   #red
sec2color = "#58fdff"   #blue
sec3color = "#fae44a"   #yellow
pitcolor = "#e39700"   # orange

def get_property(properties, key, default='noname'):
    return properties.get(key) or properties.get(key.capitalize(), default)
def process_linestring(geom, properties, gpx, circuit):
    node = geom['coordinates']
    gpx_track = gpxpy.gpx.GPXTrack(name=properties["Name"])
    gpx.tracks.append(gpx_track)
    gpx_segment = gpxpy.gpx.GPXTrackSegment()
    gpx_track.segments.append(gpx_segment)
    cnt = 0
    for coord in node:
        gpx_segment.points.append(gpxpy.gpx.GPXTrackPoint(coord[1],  coord[0]))
        cnt += 1
def process_point(geom, properties, custom_symbol, gpx, circuit):
    node = geom['coordinates']
    new_wpt = gpxpy.gpx.GPXWaypoint()
    new_wpt.name = get_property(properties, 'f1')
    symbol = properties.get('sym')
    if symbol is None and custom_symbol != "":
        new_wpt.symbol = custom_symbol
    else:
        new_wpt.symbol = symbol
    new_wpt.latitude, new_wpt.longitude = node[1], node[0]
    gpx.waypoints.append(new_wpt)
def process_geometry(geom, properties, custom_symbol, gpx, circuit):
    geom_type = geom['type']
    if geom_type == 'LineString':
        process_linestring(geom, properties, gpx, circuit)
    elif geom_type == 'Point':
        process_point(geom, properties, custom_symbol, gpx, circuit)
    return
def parseGpx(gpxxml):
    try:
        gpx = parseString(gpxxml)
    except:
        print('Terminating.', file = sys.stderr)
        sys.exit(1)
    trkData = []
    pitData = []
    for track in gpx.getElementsByTagName('trk'):
        name = track.getElementsByTagName('name')
        namestr = name[0].firstChild.nodeValue
        pl = namestr.find("Pit Lane")
        if pl == -1:
            for trackseg in track.getElementsByTagName('trkseg'):
                trackSegData = []
                for point in trackseg.getElementsByTagName('trkpt'):
                    trackSegData.append(
                    (float(point.attributes['lon'].value), float(point.attributes['lat'].value))
                )
                if(trackSegData != []):
                     trkData.append(trackSegData)
        else:
            for trackseg in track.getElementsByTagName('trkseg'):
                trackSegData = []
                for point in trackseg.getElementsByTagName('trkpt'):
                    trackSegData.append(
                    (float(point.attributes['lon'].value), float(point.attributes['lat'].value))
                )
                if(trackSegData != []):
                     pitData.append(trackSegData)
    wptData = []
    for wpt in gpx.getElementsByTagName('wpt'):
        lon = wpt.attributes['lon'].value
        lat = wpt.attributes['lat'].value
        name = wpt.getElementsByTagName('name')[0].firstChild.data
        wptData.append((name, lon, lat))
    return trkData, pitData, wptData
def calcProjection(trkData, pitData):
    projectedtrkData = []
    for segment in trkData:
        projectedSegment = []
        for coord in segment:
            projectedSegment.append(mercatorProjection(coord))
        projectedtrkData.append(projectedSegment)
    projectedpitData = []
    for segment in pitData:
        projectedSegment = []
        for coord in segment:
            projectedSegment.append(mercatorProjection(coord))
        projectedpitData.append(projectedSegment)
    return projectedtrkData, projectedpitData
def extentOfProjectedData(trkData, pitData):
    minX = maxX = trkData[0][0][0]
    minY = maxY = trkData[0][0][1]
    for segment in trkData:
        for coord in segment:
            if coord[0] < minX:
                minX = coord[0]
            if coord[0] > maxX:
                maxX = coord[0]
            if coord[1] < minY:
                minY = coord[1]
            if coord[1] > maxY:
                maxY = coord[1]
    for segment in pitData:
        for coord in segment:
            if coord[0] < minX:
                minX = coord[0]
            if coord[0] > maxX:
                maxX = coord[0]
            if coord[1] < minY:
                minY = coord[1]
            if coord[1] > maxY:
                maxY = coord[1]
    return minX, maxX, minY, maxY
def moveProjectedData(trkData, pitData):
    minX, maxX, minY, maxY = extentOfProjectedData(trkData, pitData)
    movedtrkData = []
    for segment in trkData:
        movedSegment = []
        for coord in segment:
            movedSegment.append((coord[0] - minX, coord[1] - minY))
        movedtrkData.append(movedSegment)
    movedpitData = []
    for segment in pitData:
        movedSegment = []
        for coord in segment:
            movedSegment.append((coord[0] - minX, coord[1] - minY))
        movedpitData.append(movedSegment)
    return movedtrkData, movedpitData, maxX - minX, maxY - minY
def searchCircularSegments(trkData):
    circularSegments = []
    straightSegments = []
    for segment in trkData:
        if segment[0] == segment[len(segment) - 1]:
            circularSegments.append(segment)
        else:
            straightSegments.append(segment)
    return circularSegments, straightSegments
def scaleCoords(coord, height, scale):
    return coord[0] * scale, (coord[1] * -1 + height) * scale
def generateScaledSegment(segment, height, scale):
    for coord in segment:
        yield scaleCoords(coord, height, scale)
def writeSvgTrk(trkData, pitData, width, height, circuit, ind1, ind2, ind3):
    maxPixels = 3000
    dropSinglePoints = False
    if width <= maxPixels and height <= maxPixels:
        scale = 1
    elif width > height:
        scale = maxPixels / width
    else:
        scale = maxPixels / height
    fp = open("SVG/" + circuit + "p.svg", 'w')
    fp.write( '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n')
    fp.write(('<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" '
              '"http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">\n'))
    unit = 'px'
    fp.write(('<svg xmlns="http://www.w3.org/2000/svg" version="1.1" '
              'width="{width}{unit}" height="{height}{unit}" '
              'viewBox="0 0 {width} {height}">\n').format(unit = unit,
                                                          width = width * scale,
                                                          height = height * scale))
    fp.write(f'<defs><linearGradient id="gradient1" x1="0%" y1="0%" x2="100%" y2="0%"><stop offset="0%" stop-color="#000000" /><stop offset="100%" stop-color="#6d6d6d" /></linearGradient></defs>"\n')                      
    circularSegments, straightSegments = searchCircularSegments(trkData)
    realCircularSegments = []
    singlePoints = []
    for segment in circularSegments:
        # pop removed change trkData
        if len(segment) == 2:
            if dropSinglePoints == False:
                singlePoints.append(segment)
        else:
            realCircularSegments.append(segment)
    circularSegments = realCircularSegments
    if len(singlePoints) > 0:
        fp.write('<g>\n')
        for segment in singlePoints:
            x, y = scaleCoords(segment[0], height, scale)
            fp.write(
                '<circle cx="{}" cy="{}" r="0.5" style="stroke:none;fill:blue"/>\n'.format(x, y)
            )
        fp.write('</g>\n')
    if len(circularSegments) > 0:
        fp.write('<g>\n')
        for segment in circularSegments:
            fp.write('<path d="M')
            for x, y in generateScaledSegment(segment, height, scale):
                fp.write(' {} {}'.format(x, y))
            fp.write('" style="fill:url(#gradient1);stroke:none"/>\n')
            if (ind3>ind2 and ind2>ind1 and ind3>ind1):
                #123 6 1:2s1 2:3s2 3:s3b :1s3e
                sector1 = segment[ind1:ind2+1]
                sector2 = segment[ind2:ind3+1]
                sector3b = segment[ind3:]
                sector3e = segment[:ind1+1]
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector1, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec1color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector2, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec2color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector3b, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec3color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector3e, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec3color))
            if (ind1>ind3 and ind3>ind2 and ind1>ind2):   
                #231 4 1:s1b :2s1e 2:3s2 3:1s3
                sector1b = segment[ind1:]
                sector1e = segment[:ind2+1]
                sector2 = segment[ind2:ind3+1]
                sector3 = segment[ind3:ind1+1]
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector1b, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec1color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector1e, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec1color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector2, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec2color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector3, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec3color))
            if (ind2>ind1 and ind2>ind3 and ind1>ind3):
                #312 5 1:2s1 2:s2b :3s2e 3:1s3
                sector1 = segment[ind1:ind2+1]
                sector2b = segment[ind2:]
                sector2e = segment[:ind3]
                sector3 = segment[ind3:ind1+1]
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector1, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec1color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector2b, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec2color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector2e, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec2color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector3, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec3color))
            if (ind1<ind3 and ind3<ind2 and ind1<ind2):
                #132 1 :1s1b 2:s1e 3:2s2 1:3s3
                sector1b = segment[:ind1+1]
                sector1e = segment[ind2:]
                sector2 = segment[ind3:ind2+1]
                sector3 = segment[ind1:ind3+1]
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector1b, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec1color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector1e, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec1color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector2, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec2color))
                fp.write('<path d="M')
                for x, y in generateScaledSegment(sector3, height, scale):
                    fp.write(' {} {}'.format(x, y))
                fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(sec3color))
        fp.write('</g>\n')            
    if len(straightSegments) > 0:
        fp.write('<g>\n')
        for segment in straightSegments:
            fp.write('<path d="M')
            for x, y in generateScaledSegment(segment, height, scale):
                fp.write(' {} {}'.format(x, y))
            fp.write('" style="fill:none;stroke:blue"/>\n')
        fp.write('</g>\n')
    circularSegments, straightSegments = searchCircularSegments(pitData)
    if len(straightSegments) > 0:
        fp.write('<g>\n')
        for segment in straightSegments:
            fp.write('<path d="M')
            for x, y in generateScaledSegment(segment, height, scale):
                fp.write(' {} {}'.format(x, y))
            fp.write('" style="fill:none;stroke-width:7;stroke:{}"/>\n'.format(pitcolor))
        fp.write('</g>\n')
    fp.write('</svg>\n')
    fp.close()
def GeoJSON_to_SVG(cx, circuit):
    def nearestpoint(wptData, coords):
        ind1 = -1
        ind2 = -1
        ind3 = -1
        for j in range(3):
            if wptData[j][0] == "startfinish":
                np = -1
                mind = float('inf')
                coord1 = (wptData[j][2], wptData[j][1])
                for i in range(len(coords)):
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i
                ind1 = np
        for j in range(3):
            if wptData[j][0] == "sector1":
                np = -1
                mind = float('inf')
                coord1 = (wptData[j][2], wptData[j][1])
                for i in range(len(coords)):
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i        
                ind2 = np
        for j in range(3):
            if wptData[j][0] == "sector2":
                np = -1
                mind = float('inf')
                coord1 = (wptData[j][2], wptData[j][1])
                for i in range(len(coords)):
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i        
                ind3 = np
        if (ind1<ind3 and ind3<ind2 and ind1<ind2):
            print("132 1 :1s1b 2:s1e 3:2s2 1:3s3", circuit)
        if (ind2<ind1 and ind2<ind3 and ind1<ind3):
            print("213 2 2:1s1 :2s2b 3:s2e 1:3s3", circuit)                                   
        if (ind3<ind2 and ind2<ind1 and ind3<ind1):
            print("321 3 2:1s1 3:2s2 :3s3b 1:s3e", circuit)
        if (ind1>ind3 and ind3>ind2 and ind1>ind2):
            print("231 4 1:s1b :2s1e 2:3s2 3:1s3", circuit)      
        if (ind2>ind1 and ind2>ind3 and ind1>ind3):
            print("312 5 1:2s1 2:s2b :3s2e 3:1s3", circuit) 
        if (ind3>ind2 and ind2>ind1 and ind3>ind1):
            print("123 6 1:2s1 2:3s2 3:s3b :1s3e", circuit)	       
        return ind1, ind2, ind3
    custom_symbol = "Red"
    with open('GeoJSON/' + circuit + 'p.geojson', 'r') as infile:
        geodata = json.load(infile)
    gpx = gpxpy.gpx.GPX()
    for feature in geodata['features']:
        geom = feature['geometry']
        properties = feature['properties']
        process_geometry(geom, properties, custom_symbol, gpx, circuit)
    gpxxml = gpx.to_xml()
    origtrkData, origpitData, wptData = parseGpx(gpxxml)
    trkData, pitData = calcProjection(origtrkData, origpitData)
    trkData, pitData, width, height = moveProjectedData(trkData, pitData)
    ind1, ind2, ind3 = nearestpoint(wptData, origtrkData[0])
    print(ind1, ind2, ind3)
    writeSvgTrk(trkData, pitData, width, height, circuit, ind1, ind2, ind3)
    return
def mercatorProjection(coord):
    r = 6378137.0
    x = r * coord[0] * math.pi / 180.0
    y = r * math.log(math.tan((math.pi / 4.0) + ((coord[1] * math.pi / 180.0) / 2.0)))
    return x, y

if sys.platform[0] == 'l':
    path = '/home/jan/git/Racen'
if sys.platform[0] == "w":
    path = "C:/Users/janbo/OneDrive/Documents/GitHub/Racen"
    os.chdir(path)
cwd = os.getcwd()
#print(cwd)
circuitsdata = []
file_to_open = "Data/Circuits2027.csv"
with open(file_to_open, 'r') as file:
    csvreader = csv.reader(file, delimiter = ';')
    count = 0
    for row in csvreader:
        circuitsdata.append(row)
        count += 1
#print(count)
for i in range(len(circuitsdata)):
    #if circuitsdata[i][1] == "at-1969" or circuitsdata[i][1] == "ae-2009" or circuitsdata[i][1] == "au-1953" or circuitsdata[i][1] == "az-2016" or circuitsdata[i][1] == "be-1925" or circuitsdata[i][1] == "bh-2002"or circuitsdata[i][1] == "br-1940" or circuitsdata[i][1] == "ca-1978" or circuitsdata[i][1] == "cn-2004"or circuitsdata[i][1] == "gb-1948" or circuitsdata[i][1] == "hu-1986" or circuitsdata[i][1] == "it-1922" or circuitsdata[i][1] == "jp-1962" or circuitsdata[i][1] == "mc-1929" or circuitsdata[i][1] == "mx-1962" or circuitsdata[i][1] == "pt-2008" or circuitsdata[i][1] == "qa-2004" or circuitsdata[i][1] == "sa-2021" or circuitsdata[i][1] == "sg-2008" or circuitsdata[i][1] == "tr-2005" or circuitsdata[i][1] == "us-2012" or circuitsdata[i][1] == "us-2022" or circuitsdata[i][1] == "us-2023":
    #if not circuitsdata[i][1] == "es-2026":
    if circuitsdata[i][1] == "be-1925" or circuitsdata[i][1] == "es-2026":
    #if True:
        cx = i
        print(cx, "GPX_to_SVG", circuitsdata[cx][1])
        GeoJSON_to_SVG(cx, circuitsdata[cx][1])
key = input("Wait")
