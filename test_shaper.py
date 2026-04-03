#!/usr/bin/env python

###
### This file is generated automatically by SALOME v9.14.0 with dump python functionality
###

import sys
import salome

salome.salome_init()
import salome_notebook
notebook = salome_notebook.NoteBook()
sys.path.insert(0, r'/home/julesarnaud/code')

###
### SHAPER component
###

from SketchAPI import *

from salome.shaper import model

model.begin()
partSet = model.moduleDocument()

### Create Part
Part_1 = model.addPart(partSet)
Part_1_doc = Part_1.document()

### Create Sketch
Sketch_1 = model.addSketch(Part_1_doc, model.defaultPlane("XOY"))

### Create SketchLine
SketchLine_1 = Sketch_1.addLine(10.00000000000036, 0.1000000000006657, -6.458968417507286e-14, 0.1000000000005654)

### Create SketchLine
SketchLine_2 = Sketch_1.addLine(-6.458968417507286e-14, 0.1000000000005654, -1.025694651887422e-26, 0)

### Create SketchLine
SketchLine_3 = Sketch_1.addLine(-1.025694651887422e-26, 0, 10.0000000000004, 6.090042368444844e-13)

### Create SketchLine
SketchLine_4 = Sketch_1.addLine(10.0000000000004, 6.090042368444844e-13, 10.00000000000036, 0.1000000000006657)
Sketch_1.setCoincident(SketchLine_4.endPoint(), SketchLine_1.startPoint(), True)
Sketch_1.setCoincident(SketchLine_1.endPoint(), SketchLine_2.startPoint(), True)
Sketch_1.setCoincident(SketchLine_2.endPoint(), SketchLine_3.startPoint(), True)
Sketch_1.setCoincident(SketchLine_3.endPoint(), SketchLine_4.startPoint(), True)
Sketch_1.setPerpendicular(SketchLine_1.result(), SketchLine_2.result(), True)
Sketch_1.setPerpendicular(SketchLine_2.result(), SketchLine_3.result(), True)
Sketch_1.setPerpendicular(SketchLine_3.result(), SketchLine_4.result(), True)
Sketch_1.setLength(SketchLine_1.result(), 10, True)
Sketch_1.setLength(SketchLine_4.result(), 0.1, True)

### Create SketchProjection
SketchProjection_1 = Sketch_1.addProjection(model.selection("VERTEX", "PartSet/Origin"), False)
SketchPoint_1 = SketchProjection_1.createdFeature()
Sketch_1.setCoincident(SketchLine_2.endPoint(), SketchAPI_Point(SketchPoint_1).coordinates(), True)

### Create SketchConstraintAngle

### Create SketchProjection

### Create SketchConstraintAngle
SketchProjection_2 = Sketch_1.addProjection(model.selection("EDGE", "PartSet/OX"), False)

### Create SketchConstraintAngle
SketchLine_5 = SketchProjection_2.createdFeature()

### Create SketchConstraintAngle
Sketch_1.setAngle(SketchLine_1.result(), SketchLine_5.result(), 0, type = "Direct", is_active = True)
model.do()

### Create Face
Face_1 = model.addFace(Part_1_doc, [model.selection("FACE", "Sketch_1/Face-SketchLine_1r-SketchLine_2f-SketchLine_3f-SketchLine_4f")])

### Create Extrusion
Extrusion_1 = model.addExtrusion(Part_1_doc, [model.selection("COMPOUND", "all-in-Face_1")], model.selection(), 10, 0, "Faces|Wires")

model.end()

###
### SHAPERSTUDY component
###

model.publishToShaperStudy()
import SHAPERSTUDY
Extrusion_1_1, = SHAPERSTUDY.shape(model.featureStringId(Extrusion_1))
###
### PARAVIS component
###

import pvsimple
pvsimple.ShowParaviewView()
# trace generated using paraview version 5.11.0
#import paraview
#paraview.compatibility.major = 5
#paraview.compatibility.minor = 11

#### import the simple module from the paraview
from pvsimple import *
#### disable automatic camera reset on 'Show'
pvsimple._DisableFirstRenderCameraReset()

# create a new 'MED Reader'
resu_therelecstatrmed = MEDReader(registrationName='resu_therelecstat.rmed', FileNames=['/home/julesarnaud/software/agc/test_cases/zzzz607/resu_therelecstat.rmed'])

# get animation scene
animationScene1 = GetAnimationScene()

# get the time-keeper
timeKeeper1 = GetTimeKeeper()

# update animation scene based on data timesteps
animationScene1.UpdateAnimationUsingDataTimeSteps()

# get active view
renderView1 = GetActiveViewOrCreate('RenderView')

# show data in view
resu_therelecstatrmedDisplay = Show(resu_therelecstatrmed, renderView1, 'UnstructuredGridRepresentation')

# trace defaults for the display properties.
resu_therelecstatrmedDisplay.Representation = 'Surface'

# reset view to fit data
renderView1.ResetCamera(False)

# get the material library
materialLibrary1 = GetMaterialLibrary()

# update the view to ensure updated data information
renderView1.Update()

# set scalar coloring
ColorBy(resu_therelecstatrmedDisplay, ('POINTS', 'resu_theTEMP', 'Magnitude'))

# rescale color and/or opacity maps used to include current data range
resu_therelecstatrmedDisplay.RescaleTransferFunctionToDataRange(True, False)

# show color bar/color legend
resu_therelecstatrmedDisplay.SetScalarBarVisibility(renderView1, True)

# get color transfer function/color map for 'resu_theTEMP'
resu_theTEMPLUT = GetColorTransferFunction('resu_theTEMP')

# get opacity transfer function/opacity map for 'resu_theTEMP'
resu_theTEMPPWF = GetOpacityTransferFunction('resu_theTEMP')

# get 2D transfer function for 'resu_theTEMP'
resu_theTEMPTF2D = GetTransferFunction2D('resu_theTEMP')

# set scalar coloring
ColorBy(resu_therelecstatrmedDisplay, ('POINTS', 'resu_theTEMP', 'TEMP'))

# rescale color and/or opacity maps used to exactly fit the current data range
resu_therelecstatrmedDisplay.RescaleTransferFunctionToDataRange(False, False)

# Update a scalar bar component title.
UpdateScalarBarsComponentTitle(resu_theTEMPLUT, resu_therelecstatrmedDisplay)

# rescale color and/or opacity maps used to exactly fit the current data range
resu_therelecstatrmedDisplay.RescaleTransferFunctionToDataRange(False, True)

# get color legend/bar for resu_theTEMPLUT in view renderView1
resu_theTEMPLUTColorBar = GetScalarBar(resu_theTEMPLUT, renderView1)

# change scalar bar placement
resu_theTEMPLUTColorBar.WindowLocation = 'Any Location'
resu_theTEMPLUTColorBar.Position = [0.7293682413204325, 0.575093532870123]
resu_theTEMPLUTColorBar.ScalarBarLength = 0.32999999999999996

# set scalar coloring
ColorBy(resu_therelecstatrmedDisplay, ('POINTS', 'resu_theTEMP', 'E1'))

# rescale color and/or opacity maps used to exactly fit the current data range
resu_therelecstatrmedDisplay.RescaleTransferFunctionToDataRange(False, False)

# Update a scalar bar component title.
UpdateScalarBarsComponentTitle(resu_theTEMPLUT, resu_therelecstatrmedDisplay)

# Rescale transfer function
resu_theTEMPLUT.RescaleTransferFunction(-4.967187674006231e-16, 99.9999999999942)

# Rescale transfer function
resu_theTEMPPWF.RescaleTransferFunction(-4.967187674006231e-16, 99.9999999999942)

# change scalar bar placement
resu_theTEMPLUTColorBar.Position = [0.7168468981217986, 0.5825761624799572]

# change representation type
resu_therelecstatrmedDisplay.SetRepresentationType('Surface With Edges')

#### saving camera placements for all active views
# current camera placement for renderView1
renderView1.CameraPosition = [344.5006431105148, -222.5438744844577, 205.98585384440648]
renderView1.CameraFocalPoint = [100.0, 10.000000000002391, 10.000000000006452]
renderView1.CameraViewUp = [-0.24836192781138347, 0.4581614465052412, 0.8534661339209884]
renderView1.CameraParallelScale = 100.99504938362328

if salome.sg.hasDesktop():
  salome.sg.updateObjBrowser()
