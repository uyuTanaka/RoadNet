"""
Model exported as python.
Name : DataGeneration
Group : Photo2RoadInfo_bySegment
With QGIS : 32216
"""

from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterMapLayer
from qgis.core import QgsProcessingParameterString
from qgis.core import QgsFeatureSink, QgsProcessingParameterFeatureSink
from qgis.core import QgsProcessingUtils

from qgis.PyQt.QtCore import QCoreApplication

import processing


class Photo2RoadInfo_bySegment(QgsProcessingAlgorithm):

    OUTPUT = 'Output'

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterMapLayer('photodata', self.tr('Target Layer'), defaultValue=None, types=[QgsProcessing.TypeVectorAnyGeometry]))
        self.addParameter(QgsProcessingParameterMapLayer('roadcenter', self.tr('Road Inventory Data'), defaultValue=None, types=[QgsProcessing.TypeVectorLine]))
        self.addParameter(QgsProcessingParameterFeatureSink(
                self.OUTPUT,
                self.tr('Output layer')
            )
        )

    def processAlgorithm(self, parameters, context, model_feedback):
        # Use a multi-step feedback, so that individual child algorithm progress reports are adjusted for the
        # overall progress through the model
        feedback = QgsProcessingMultiStepFeedback(3, model_feedback)
        results = {}
        outputs = {}

        # Join attributes by nearest
        alg_params = {
            'DISCARD_NONMATCHING': False,
            'FIELDS_TO_COPY': ['fid','road_id','kilometer_post','road_structure_index','traffic_lane','axis_degree', 'path_folder', 'file_name', 'length'],
            'INPUT': parameters['photodata'],
            'INPUT_2': parameters['roadcenter'],
            'MAX_DISTANCE': None,
            'NEIGHBORS': 1,
            'PREFIX': '',
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['JoinAttributesByNearest'] = processing.run('native:joinbynearest', alg_params, context=context, feedback=feedback, is_child_algorithm=True)


        source = QgsProcessingUtils.mapLayerFromString(outputs['JoinAttributesByNearest']['OUTPUT'], context)

        feedback.setCurrentStep(2)
        if feedback.isCanceled():
            return {}

        (sink, dest_id) = self.parameterAsSink(parameters, self.OUTPUT,
                context, source.fields(), source.wkbType(), source.sourceCrs())

        features = source.getFeatures()

        for current, feature in enumerate(features):
            # Stop the algorithm if cancel button has been clicked
            if feedback.isCanceled():
                break

            # Add a feature in the sink
            sink.addFeature(feature, QgsFeatureSink.FastInsert)

        return results

    def name(self):
        return 'Set road info (point)'

    def displayName(self):
        return self.tr(self.name())

    def group(self):
        return self.tr(self.groupId())

    def groupId(self):
        return 'Report'

    def tr(self, string):
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return Photo2RoadInfo_bySegment()
