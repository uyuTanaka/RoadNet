# -*- coding: utf-8 -*-

from typing import Any, Optional

from qgis.core import QgsProcessing
from qgis.core import QgsProcessingAlgorithm
from qgis.core import QgsProcessingContext
from qgis.core import QgsProcessingFeedback, QgsProcessingMultiStepFeedback
from qgis.core import QgsProcessingParameterFeatureSource
from qgis.core import QgsProcessingParameterNumber
from qgis.core import QgsProcessingParameterString
from qgis.core import QgsProcessingParameterCrs
from qgis.core import QgsProcessingParameterEnum
from qgis.core import QgsCoordinateReferenceSystem
from qgis import processing


class Perpendicularline(QgsProcessingAlgorithm):

    def initAlgorithm(self, config: Optional[dict[str, Any]] = None):
        self.addParameter(QgsProcessingParameterFeatureSource('input_layer', 'Input Line Layer', types=[QgsProcessing.TypeVectorLine], defaultValue=None))
        self.addParameter(QgsProcessingParameterNumber('interval', 'Interval Distance (m)', type=QgsProcessingParameterNumber.Double, minValue=0, defaultValue=101))
        self.addParameter(QgsProcessingParameterNumber('left_length', 'Left Extension Length (m)', type=QgsProcessingParameterNumber.Double, minValue=0, defaultValue=400))
        self.addParameter(QgsProcessingParameterNumber('right_length', 'Right Extension Length (m)', type=QgsProcessingParameterNumber.Double, minValue=0, defaultValue=400))
        
        self.addParameter(QgsProcessingParameterEnum('direction_preset', 'Direction Preset', options=['Toward Upstream (Right=R, Left=L)', 'Toward Downstream (Right=L, Left=R)'], allowMultiple=False, usesStaticStrings=False, defaultValue=[0]))
        
        self.addParameter(QgsProcessingParameterNumber('starting_number', 'Starting Number', type=QgsProcessingParameterNumber.Double, defaultValue=0))
        self.addParameter(QgsProcessingParameterCrs('destination_crs', 'Destination CRS', defaultValue='EPSG:3857'))
        self.addParameter(QgsProcessingParameterString('layer_name', 'Output Layer Name', multiLine=False, defaultValue='Perpendicular_Line_Layer'))

    def processAlgorithm(self, parameters: dict[str, Any], context: QgsProcessingContext, model_feedback: QgsProcessingFeedback) -> dict[str, Any]:
        feedback = QgsProcessingMultiStepFeedback(9, model_feedback)
        results = {}
        outputs = {}

        # 1. ReprojectLayer to EPSG:3857
        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': parameters['input_layer'],
            'OPERATION': None,
            'TARGET_CRS': QgsCoordinateReferenceSystem('EPSG:3857'),
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ReprojectLayerMetric'] = processing.run('native:reprojectlayer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(1)
        if feedback.isCanceled():
            return {}

        # 2. Points along geometry
        alg_params = {
            'DISTANCE': parameters['interval'],
            'END_OFFSET': 0,
            'INPUT': outputs['ReprojectLayerMetric']['OUTPUT'],
            'START_OFFSET': parameters['starting_number'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['PointsAlongGeometry'] = processing.run('native:pointsalonglines', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(2)
        if feedback.isCanceled():
            return {}

        # Determine Left/Right Attributes based on Preset
        preset_idx = parameters['direction_preset']
        if preset_idx == 0:
            right_attr = 'R'
            left_attr = 'L'
        else:
            right_attr = 'L'
            left_attr = 'R'

        # 3. Geometry by expression (Left)
        left_dist = float(parameters['left_length'])
        expr_left = f'make_line($geometry, project($geometry, {left_dist}, radians("angle"-90)))'
        alg_params = {
            'EXPRESSION': expr_left,
            'INPUT': outputs['PointsAlongGeometry']['OUTPUT'],
            'OUTPUT_GEOMETRY': 1,  # Line
            'WITH_M': False,
            'WITH_Z': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['GeomLeft'] = processing.run('native:geometrybyexpression', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(3)
        if feedback.isCanceled():
            return {}

        # 4. Geometry by expression (Right)
        right_dist = float(parameters['right_length'])
        expr_right = f'make_line($geometry, project($geometry, {right_dist}, radians("angle"+90)))'
        alg_params = {
            'EXPRESSION': expr_right,
            'INPUT': outputs['PointsAlongGeometry']['OUTPUT'],
            'OUTPUT_GEOMETRY': 1,  # Line
            'WITH_M': False,
            'WITH_Z': False,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['GeomRight'] = processing.run('native:geometrybyexpression', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(4)
        if feedback.isCanceled():
            return {}

        # 5. Field Calculator (Left)
        alg_params = {
            'FIELD_LENGTH': 10,
            'FIELD_NAME': 'side_flag',
            'FIELD_PRECISION': 0,
            'FIELD_TYPE': 2,  # String
            'FORMULA': f"'{left_attr}'",
            'INPUT': outputs['GeomLeft']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['CalcLeft'] = processing.run('native:fieldcalculator', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(5)
        if feedback.isCanceled():
            return {}

        # 6. Field Calculator (Right)
        alg_params = {
            'FIELD_LENGTH': 10,
            'FIELD_NAME': 'side_flag',
            'FIELD_PRECISION': 0,
            'FIELD_TYPE': 2,  # String
            'FORMULA': f"'{right_attr}'",
            'INPUT': outputs['GeomRight']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['CalcRight'] = processing.run('native:fieldcalculator', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(6)
        if feedback.isCanceled():
            return {}

        # 7. Merge Vector Layers
        alg_params = {
            'CRS': QgsCoordinateReferenceSystem('EPSG:3857'),
            'LAYERS': [outputs['CalcLeft']['OUTPUT'], outputs['CalcRight']['OUTPUT']],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['MergeLayers'] = processing.run('native:mergevectorlayers', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(7)
        if feedback.isCanceled():
            return {}

        # 8. Reproject to Destination CRS
        alg_params = {
            'CONVERT_CURVED_GEOMETRIES': False,
            'INPUT': outputs['MergeLayers']['OUTPUT'],
            'OPERATION': None,
            'TARGET_CRS': parameters['destination_crs'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ReprojectToTarget'] = processing.run('native:reprojectlayer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(8)
        if feedback.isCanceled():
            return {}

        # 9. Load layer into project
        alg_params = {
            'INPUT': outputs['ReprojectToTarget']['OUTPUT'],
            'NAME': parameters['layer_name']
        }
        outputs['LoadLayerIntoProject'] = processing.run('native:loadlayer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
        return results

    def name(self) -> str:
        return 'PerpendicularLine'

    def displayName(self) -> str:
        return '2 Generate Perpendicular Lines'

    def group(self) -> str:
        return 'Inventory'

    def groupId(self) -> str:
        return 'Inventory'

    def shortHelpString(self) -> str:
        return (
            "This algorithm generates perpendicular cross-section lines along an input center line.\n\n"
            "It automatically splits each cross-section into a discrete Left segment and Right segment, allowing you to assign independent extension lengths and flag them with a custom direction attribute ('L' or 'R')."
        )

    def createInstance(self):
        return self.__class__()
