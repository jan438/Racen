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
silverhead = '#4b6777'
rustedgold = '#ce9e62'

def get_property(properties, key, default='noname'):
    return properties.get(key) or properties.get(key.capitalize(), default)
def process_linestring(geom, properties, gpx, circuit):
    node = geom['coordinates']
    gpx_track = gpxpy.gpx.GPXTrack(name=circuit)
    gpx.tracks.append(gpx_track)
    gpx_segment = gpxpy.gpx.GPXTrackSegment()
    gpx_track.segments.append(gpx_segment)
    cnt = 0
    for coord in node:
        gpx_segment.points.append(gpxpy.gpx.GPXTrackPoint(coord[1],  coord[0]))
        cnt += 1
    print(circuit, "linestring", cnt)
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
    #print(circuit, "point", new_wpt.name)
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
    for track in gpx.getElementsByTagName('trk'):
        for trackseg in track.getElementsByTagName('trkseg'):
            trackSegData = []
            for point in trackseg.getElementsByTagName('trkpt'):
                trackSegData.append(
                    (float(point.attributes['lon'].value), float(point.attributes['lat'].value))
                )
            if(trackSegData != []):
                trkData.append(trackSegData)
    wptData = []
    for wpt in gpx.getElementsByTagName('wpt'):
        lon = wpt.attributes['lon'].value
        lat = wpt.attributes['lat'].value
        name = wpt.getElementsByTagName('name')[0].firstChild.data
        wptData.append((name, lon, lat))
    return trkData, wptData
def calcProjection(trkData):
    projectedData = []
    for segment in trkData:
        projectedSegment = []
        for coord in segment:
            projectedSegment.append(mercatorProjection(coord))
        projectedData.append(projectedSegment)
    return projectedData
def extentOfProjectedData(trkData):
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
    return minX, maxX, minY, maxY
def moveProjectedData(trkData):
    minX, maxX, minY, maxY = extentOfProjectedData(trkData)
    movedtrkData = []
    for segment in trkData:
        movedSegment = []
        for coord in segment:
            movedSegment.append((coord[0] - minX, coord[1] - minY))
        movedtrkData.append(movedSegment)
    return movedtrkData, maxX - minX, maxY - minY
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
def writeSvgTrk(trkData, width, height, circuit):
    rastermode = False
    maxPixels = 3000
    dropSinglePoints = False
    if width <= maxPixels and height <= maxPixels:
        scale = 1
    elif width > height:
        scale = maxPixels / width
    else:
        scale = maxPixels / height
    fp = open("SVG/" + circuit + "x.svg", 'w')
    fp.write( '<?xml version="1.0" encoding="UTF-8" standalone="no"?>\n')
    fp.write(('<!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" '
              '"http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd">\n'))
    unit = 'px'
    fp.write(('<svg xmlns="http://www.w3.org/2000/svg" version="1.1" '
              'width="{width}{unit}" height="{height}{unit}" '
              'viewBox="0 0 {width} {height}">\n').format(unit = unit,
                                                          width = width * scale,
                                                          height = height * scale))
    fp.write(f'<defs><radialGradient id="grad1" cx="{cx}%" cy="{cy}%" r="7%"><stop offset="0%" stop-color="{rustedgold}" /><stop offset="100%" stop-color="{silverhead}" /></radialGradient><radialGradient id="grad2" cx="50%" cy="50%" r="50%" fx="50%" fy="50%"><stop offset="50%" stop-color="#ce9e62" /><stop offset="100%" stop-color="#4b6777" /></radialGradient></defs>')
    circularSegments, straightSegments = searchCircularSegments(trkData)
    realCircularSegments = []
    singlePoints = []
    for segment in circularSegments:
        segment.pop()
        if len(segment) == 1:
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
            fp.write(' Z" style="fill:#4b6777;stroke:none"/>\n')
            fp.write('<circle r="{}" cx="{}" cy="{}" fill="url(#grad2)" />\n'.format(sf, cx, cy))
        if rastermode:
            fp.write('<circle r="{}" cx="{}" cy="{}" fill="red" />\n'.format(sf, cx, cy))
        fp.write('</g>\n')
    if len(straightSegments) > 0:
        fp.write('<g>\n')
        for segment in straightSegments:
            fp.write('<path d="M')
            for x, y in generateScaledSegment(segment, height, scale):
                fp.write(' {} {}'.format(x, y))
            fp.write('" style="fill:none;stroke-width:7;stroke:blue"/>\n')
        fp.write('</g>\n')
    fp.write('</svg>\n')
    fp.close()
def GeoJSON_to_SVG(cx, cy, sf, circuit):
    def nearestpoint(wptData, coords):
        ind = []
        for j in range(3):
            if wptData[j][0] == "startfinish":
                np = -1
                mind = float('inf')
                for i in range(len(coords)):
                    coord1 = (wptData[0][2], wptData[0][1])
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i
                ind.append(np)
        for j in range(3):
            if wptData[j][0] == "sector1":
                np = -1
                mind = float('inf')
                for i in range(len(coords)):
                    coord1 = (wptData[1][2], wptData[1][1])
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i        
                ind.append(np)
        for j in range(3):
            if wptData[j][0] == "sector2":
                np = -1
                mind = float('inf')
                for i in range(len(coords)):
                    coord1 = (wptData[2][2], wptData[2][1])
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i        
                ind.append(np)
        return ind
    custom_symbol = "Red"
    with open('GeoJSON/' + circuit + 's.geojson', 'r') as infile:
        geodata = json.load(infile)
    gpx = gpxpy.gpx.GPX()
    for feature in geodata['features']:
        geom = feature['geometry']
        properties = feature['properties']
        process_geometry(geom, properties, custom_symbol, gpx, circuit)
    gpxxml = gpx.to_xml()
    origtrkData, wptData = parseGpx(gpxxml)
    print("after parseGpx", len(origtrkData[0]))
    if origtrkData == []:
        print('No data to convert. Terminating.', file = sys.stderr)
        sys.exit(1)
    print("wptData", wptData[0][0], wptData[1][0], wptData[2][0])
    trkData = calcProjection(origtrkData)
    trkData, width, height = moveProjectedData(trkData)
    ind = nearestpoint(wptData, origtrkData[0])
    print("indices", ind[0], ind[1], ind[2])
    print("before SvgTrk", len(trkData[0]))
    writeSvgTrk(trkData, width, height, circuit)
    return
def ScaleGeoJSON(cx, cy, sf, circuit):
    def nearestpoint(wptData, coords):
        ind = []
        for j in range(3):
            if wptData[j][0] == "startfinish":
                np = -1
                mind = float('inf')
                for i in range(len(coords)):
                    coord1 = (wptData[0][2], wptData[0][1])
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i
                ind.append(np)
        for j in range(3):
            if wptData[j][0] == "sector1":
                np = -1
                mind = float('inf')
                for i in range(len(coords)):
                    coord1 = (wptData[1][2], wptData[1][1])
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i        
                ind.append(np)
        for j in range(3):
            if wptData[j][0] == "sector2":
                np = -1
                mind = float('inf')
                for i in range(len(coords)):
                    coord1 = (wptData[2][2], wptData[2][1])
                    coord2 = (coords[i][1], coords[i][0])
                    d = great_circle(coord1, coord2).km
                    if d < mind:
                        mind = d
                        np = i        
                ind.append(np)
        return ind
    custom_symbol = "Red"
    with open('GeoJSON/' + circuit + 's.geojson', 'r') as infile:
        geodata = json.load(infile)
    gpx = gpxpy.gpx.GPX()
    for feature in geodata['features']:
        geom = feature['geometry']
        properties = feature['properties']
        process_geometry(geom, properties, custom_symbol, gpx, circuit)
    gpxxml = gpx.to_xml()
    origtrkData, wptData = parseGpx(gpxxml)
    print("after parseGpx", len(origtrkData[0]))
    if origtrkData == []:
        print('No data to convert. Terminating.', file = sys.stderr)
        sys.exit(1)
    print("wptData", wptData[0][0], wptData[1][0], wptData[2][0])
    trkData = calcProjection(origtrkData)
    trkData, width, height = moveProjectedData(trkData)
    ind = nearestpoint(wptData, origtrkData[0])
    print("indices", ind[0], ind[1], ind[2])
    print("before SvgTrk", len(trkData[0]))
    writeSvgTrk(trkData, width, height, circuit)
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
    #if circuitsdata[i][1] == "at-1969":
    if True:
        print(i, "GPX_to_SVG", circuitsdata[i][1])
        cx = -1
        cy = -1
        sf = 0
        ScaleGeoJSON(cx, cy, sf, circuitsdata[i][1])
        cx = int(circuitsdata[i][32])
        cy = int(circuitsdata[i][33])
        sf = int(circuitsdata[i][34])
        GeoJSON_to_SVG(cx, cy, sf, circuitsdata[i][1])
key = input("Wait")
