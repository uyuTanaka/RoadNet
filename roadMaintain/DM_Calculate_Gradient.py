# -*- coding: utf-8 -*-

"""
Name : Calculate_Gradient
Group : Analysis
"""

from typing import Any, Optional

from qgis.PyQt.QtCore import QCoreApplication, QVariant
from qgis.core import (
    QgsProcessing,
    QgsProcessingAlgorithm,
    QgsProcessingContext,
    QgsProcessingFeedback,
    QgsProcessingMultiStepFeedback,
    QgsProcessingParameterFeatureSource,
    QgsProcessingParameterRasterLayer,
    QgsProcessingParameterFeatureSink,
    QgsProcessingUtils,
    QgsField,
    QgsFeatureSink
)
from qgis import processing


class Calculate_Gradient(QgsProcessingAlgorithm):

    def initAlgorithm(self, config: Optional[dict[str, Any]] = None):
        self.addParameter(
            QgsProcessingParameterFeatureSource(
                'input_layer',
                self.tr('Input Line Layer'),
                types=[QgsProcessing.TypeVectorLine],
                defaultValue=None
            )
        )
        self.addParameter(
            QgsProcessingParameterRasterLayer(
                'dem_data',
                self.tr('DEM Data (Optional for 2D Lines)'),
                optional=True,
                defaultValue=None
            )
        )
        self.addParameter(
            QgsProcessingParameterFeatureSink(
                'output_layer',
                self.tr('Output Layer with Gradient')
            )
        )

    def processAlgorithm(self, parameters: dict[str, Any], context: QgsProcessingContext, model_feedback: QgsProcessingFeedback) -> dict[str, Any]:
        feedback = QgsProcessingMultiStepFeedback(3, model_feedback)
        results = {}

        source = self.parameterAsSource(parameters, 'input_layer', context)
        input_layer = parameters['input_layer']
        dem_layer = parameters.get('dem_data')

        current_layer = input_layer

        # Step 1: Drape Z from DEM if DEM layer is provided
        if dem_layer:
            alg_params = {
                'BAND': 1,
                'INPUT': current_layer,
                'RASTER': dem_layer,
                'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
            }
            draped = processing.run('native:setzfromraster', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
            current_layer = draped['OUTPUT']

        feedback.setCurrentStep(1)
        if feedback.isCanceled():
            return {}

        # Step 2: Prepare Fields & Feature Sink
        source_mapped = QgsProcessingUtils.mapLayerFromString(str(current_layer), context)
        if source_mapped:
            fields = source_mapped.fields()
        else:
            fields = source.fields()

        if 'gradient' not in fields.names():
            fields.append(QgsField('gradient', QVariant.Double, 'double', 10, 5))

        (sink, dest_id) = self.parameterAsSink(
            parameters,
            'output_layer',
            context,
            fields,
            source.wkbType(),
            source.sourceCrs()
        )

        # Step 3: Compute Gradient ((pnt_org.z - pnt_des.z) / length)
        features = source_mapped.getFeatures() if source_mapped else source.getFeatures()

        for f in features:
            if feedback.isCanceled():
                return {}

            geom = f.geometry()
            grad_val = None

            if geom and not geom.isEmpty():
                length = geom.length()
                if length > 0:
                    first_v = geom.firstVertex()
                    num_pts = geom.constGet().numPoints() if geom.constGet() else 0
                    last_v = geom.vertexAt(num_pts - 1) if num_pts > 0 else None

                    z_org = first_v.z() if first_v and hasattr(first_v, 'z') else None
                    z_des = last_v.z() if last_v and hasattr(last_v, 'z') else None

                    if z_org is not None and z_des is not None and not (z_org == 0.0 and z_des == 0.0 and not geom.get().is3D()):
                        grad_val = float((z_org - z_des) / length)

            f.setFields(fields)
            f.setAttribute('gradient', grad_val)
            sink.addFeature(f, QgsFeatureSink.FastInsert)

        feedback.setCurrentStep(2)
        results['output_layer'] = dest_id
        return results

    def name(self) -> str:
        return 'calculate_gradient'

    def displayName(self) -> str:
        return self.tr('Calculate Line Gradient')

    def group(self) -> str:
        return self.tr('Analysis')

    def groupId(self) -> str:
        return 'Analysis'

    def shortHelpString(self) -> str:
        return self.tr(
            "This algorithm calculates the gradient/slope along line features using the formula:\n\n"
            "gradient = (Z_origin - Z_destination) / length\n\n"
            "If your line features are 2D, you can optionally provide a DEM raster layer to drape Z elevations onto the lines before calculating the gradient."
        )

    def tr(self, string: str) -> str:
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return Calculate_Gradient()
