"""
Model exported as python.
Name : Road2Segment_splitSegment
Group : 
With QGIS : 33410
"""

from qgis.PyQt.QtCore import QCoreApplication

from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterFeatureSource
from qgis.core import QgsProcessingParameterNumber
from qgis.core import QgsProcessingParameterEnum
from qgis.core import QgsExpression
import processing


class Road2segment_splitsegment(QgsProcessingAlgorithm):

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource('line', 'Line', types=[QgsProcessing.TypeVectorLine], defaultValue=None))
        self.addParameter(QgsProcessingParameterNumber('segment_length', 'Segment length', type=QgsProcessingParameterNumber.Integer, defaultValue=100))
        self.addParameter(QgsProcessingParameterNumber('start_kp', 'Start KP', type=QgsProcessingParameterNumber.Integer, defaultValue=0))
        self.addParameter(QgsProcessingParameterEnum('road_id', 'Road ID', options=['001 road name hoge','002 road name fugafuga','003 road name pico pico','004 road number 5','005 national road 245','006 test name dddd','111 aaaa','013 aho'], allowMultiple=False, usesStaticStrings=False, defaultValue=[]))
        self.addParameter(QgsProcessingParameterEnum('road_structure', 'Road Structure', options=['0 Bare road','1 Asphalt','2 Concrete','9 Other'], allowMultiple=False, usesStaticStrings=False, defaultValue=[]))
        self.addParameter(QgsProcessingParameterEnum('traffic_lane', 'Traffic Lane', options=['1 both ways','2 Inbound','3 Outbound','5 Roundabout'], allowMultiple=False, usesStaticStrings=False, defaultValue=[]))

    def processAlgorithm(self, parameters, context, model_feedback):
        # Use a multi-step feedback, so that individual child algorithm progress reports are adjusted for the
        # overall progress through the model
        feedback = QgsProcessingMultiStepFeedback(3, model_feedback)
        results = {}
        outputs = {}

        # 1 Segmentation by length
        alg_params = {
            'length': parameters['segment_length'],
            'linelayer': parameters['line'],
            'startNumber': parameters['start_kp'],
            'layername': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SegmentationByLength'] = processing.run('RoadMainte:1 Segmentation by length', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(1)
        if feedback.isCanceled():
            return {}

        # 2 Set KP
        alg_params = {
            'INPUT': outputs['SegmentationByLength']['layername'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SetKp'] = processing.run('RoadMainte:2 Set KP', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(2)
        if feedback.isCanceled():
            return {}

        # 3 Set RoadID
        alg_params = {
            'AxisDegree': -1,
            'line_layer': outputs['SetKp']['OUTPUT'],
            'roadid': QgsExpression('to_int( left( @road_id, 3))').evaluate(),
            'roadstructure': QgsExpression('to_int( left( @road_structure, 1)) ').evaluate(),
            'selectedfeatureonly': True,
            'trafficlane': QgsExpression('to_int( left( @traffic_lane , 1) )').evaluate()
        }
        outputs['SetRoadid'] = processing.run('RoadMainte:3 Set RoadID', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        return results

    def name(self):
        return '4 Split, set number, set KP, and set Road ID'

    def displayName(self):
        return self.tr(self.name())

    def group(self):
        return self.tr(self.groupId())

    def groupId(self):
        return 'Inventry'

    def tr(self, string):
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return Road2segment_splitsegment()
