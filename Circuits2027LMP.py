import os
import sys
import csv
import geojson
import random
import math
import operator
from math import radians, cos, sin
from ics import Calendar, Event
from reportlab.graphics import renderPDF
from reportlab.pdfbase import pdfmetrics  
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics  
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import inch, mm
from reportlab.lib.colors import HexColor
import xml.etree.ElementTree as ET
from svglib.svglib import svg2rlg, load_svg_file, SvgRenderer

circuitscale = 0.08
altitudescale = 0.15
worldmapscale = 0.6
worldmap_x = 118
worldmap_y = 285
locationscale = 0.017
turnscale = 0.02
cirfont = "LiberationSerif"
left_padding = 0
bottom_padding = 0
A4_height = A4[1]
A4_width = A4[0]
width = A4_width
height = A4_height

circuitcolors = ["#fcff5d","#7dfc00","#0ec434","#228c68","#8ad8e8","#235b54","#29bdab","#3998f5",
"#277da7","#3750db","#f22020","#991919","#ffcba5","#e68f66","#c56133","#c3a5b4","#632819","#ffc413",
"#f47a22","#2f2aa0","#b732cc","#772b9d","#f07cab","#d30b94","#96341c","#946aa2","#5d4c86"]

def scaleSVG(svgfile, scaling_factor):
    svg_root = load_svg_file(svgfile)
    svgRenderer = SvgRenderer(svgfile)
    drawing = svgRenderer.render(svg_root)
    scaling_x = scaling_factor
    scaling_y = scaling_factor
    drawing.width = drawing.minWidth() * scaling_x
    drawing.height = drawing.height * scaling_y
    drawing.scale(scaling_x, scaling_y)
    return drawing
    
def placeSVG(svgfile):
    svg_root = load_svg_file(svgfile)
    svgRenderer = SvgRenderer(svgfile)
    drawing = svgRenderer.render(svg_root)
    scaling_factor = float(0.04)
    max_width = float(2025.63)
    max_height = float(2250.0)
    if drawing.width > drawing.height:
        scaling_x = (max_width / float(drawing.width)) * scaling_factor
        scaling_y = scaling_x
    else:
        scaling_y = (max_height / float(drawing.height)) * scaling_factor
        scaling_x = scaling_y
    drawing.width = drawing.minWidth() * scaling_x
    drawing.height = drawing.height * scaling_y
    drawing.scale(scaling_x, scaling_y)
    return drawing
    
def scalecolorSVG(svgfile, scaling_factor, color):
    svg_root = load_svg_file(svgfile)
    svg_root.set("fill", color)
    svgRenderer = SvgRenderer(svgfile)
    drawing = svgRenderer.render(svg_root)
    scaling_x = scaling_factor
    scaling_y = scaling_factor
    drawing.width = drawing.minWidth() * scaling_x
    drawing.height = drawing.height * scaling_y
    drawing.scale(scaling_x, scaling_y)
    return drawing

if sys.platform[0] == 'l':
    path = '/home/jan/git/Racen'
if sys.platform[0] == 'w':
    path = "C:/Users/janbo/OneDrive/Documents/GitHub/Racen"
os.chdir(path)
circuitsdata = []
file_to_open = "Data/Circuits2027.csv"
with open(file_to_open, 'r') as file:
    csvreader = csv.reader(file, delimiter = ';')
    count = 0
    for row in csvreader:
        circuitsdata.append(row)
        count += 1
rowcount = 6
colcount = 5
rowheight = 125
colwidth = 115
row = 5
col = 0
bottom_margin = 20
left_margin = 10
circuitsdata = sorted(circuitsdata, key=operator.itemgetter(24))    
pdfmetrics.registerFont(TTFont('LiberationSerif', 'LiberationSerif-Regular.ttf'))
my_canvas = canvas.Canvas('PDF/Circuits2027LMP.pdf')
my_canvas.setFillColorRGB(0,0,0)
my_canvas.rect(left_padding, bottom_padding, width, height, fill=1)
my_canvas.setFillColorRGB(255,170,0)
renderPDF.draw(scaleSVG("SVG/world-map.svg", worldmapscale), my_canvas, worldmap_x, worldmap_y)
drawing = svg2rlg('SVG/F1.svg')
renderPDF.draw(drawing, my_canvas, 100, 800)
my_canvas.setFillColorRGB(255, 255, 255)
my_canvas.setFont(cirfont, 25)
my_canvas.drawString(100, 775, "2027 Circuits")
for i in range(count):
    if i == 11 or i == 13:
        col = col + 3
    circuit_x = left_margin + col * colwidth
    circuit_y = bottom_margin + row * rowheight
    altitudedrawing = scaleSVG("SVG/" + circuitsdata[i][1] + "A.svg", altitudescale)
    renderPDF.draw(altitudedrawing, my_canvas, circuit_x + 0, circuit_y + 20)
    circuitdrawing = placeSVG("SVG/" + circuitsdata[i][1] + "p.svg")
    renderPDF.draw(circuitdrawing, my_canvas, circuit_x + (colwidth - circuitdrawing.width) / 2, circuit_y + (rowheight - circuitdrawing.height) / 2 + 10)
    my_canvas.setFont(cirfont, 9)
    my_canvas.setFillColorRGB(255,170,0)
    displayname = circuitsdata[i][24]
    namewidth = pdfmetrics.stringWidth(displayname, cirfont, 9)
    my_canvas.drawString(circuit_x + (colwidth - namewidth) / 2, circuit_y, displayname)
    worldlocx = worldmap_x + float(circuitsdata[i][3])
    worldlocy = worldmap_y + float(circuitsdata[i][4])
    if worldlocx > worldmap_x:
        rot = float(circuitsdata[i][2])
        locationdrawing = scalecolorSVG("SVG/pinlocation.svg", locationscale, circuitcolors[i])
        locationdrawing.rotate(rot)
        renderPDF.draw(locationdrawing, my_canvas, worldlocx, worldlocy)
    if circuitsdata[i][9] == "a":
        renderPDF.draw(scalecolorSVG("SVG/turnleft.svg", turnscale, circuitcolors[i]), my_canvas, circuit_x +  (colwidth - namewidth) / 2 - 15, circuit_y)
    else:
        renderPDF.draw(scalecolorSVG("SVG/turnright.svg", turnscale, circuitcolors[i]), my_canvas, circuit_x + (colwidth - namewidth) / 2 - 15, circuit_y)   
    col += 1
    if col == colcount:
        row = row - 1
        col = 0
my_canvas.save()
key = input("Wait")
