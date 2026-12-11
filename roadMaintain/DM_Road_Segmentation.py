# -*- coding: utf-8 -*-

"""
Name : Road_Segmentation
Group : Inventory
"""
from qgis.PyQt.QtCore import QCoreApplication

from qgis.core import (
    QgsProcessing,
    QgsFeatureSink,
    QgsProcessingAlgorithm,
    QgsProcessingMultiStepFeedback,
    QgsProcessingParameterFeatureSource,
    QgsProcessingParameterNumber,
    QgsProcessingParameterFeatureSink,
    QgsProcessingParameterCrs,
    QgsProcessingUtils,
    QgsPointXY,
    QgsExpression,
    QgsExpressionContext
)
import processing  # type: ignore


def get_polyline_points(geom):
    """Return the first polyline part as a list of points for both LineString and MultiLineString."""
    if geom is None or geom.isEmpty():
        return None

    if geom.isMultipart():
        multi_line = geom.asMultiPolyline()
        return multi_line[0] if multi_line else None

    return geom.asPolyline() or None


def get_endPoint(source):
    """Return the end point of the center line feature."""
    line_features = source.getFeatures()
    end_point = None
    for feature in line_features:
        geom = feature.geometry()
        line = get_polyline_points(geom)
        if line:
            end_point = line[-1]
        break

    return end_point


def find_nextLine(feature_dic, feature_id=0, error_val=1.0):
    if feature_id not in feature_dic:
        return "No adjacent feature was found"
    
    feature = feature_dic[feature_id]
    geom = feature.geometry()
    line = get_polyline_points(geom)
    end_point = line[-1] if line else None

    next_id = "No adjacent feature was found"
    for f_id, f in feature_dic.items():
        if f_id == feature_id:
            continue

        f_geom = f.geometry()
        f_line = get_polyline_points(f_geom)
        start_point = f_line[0] if f_line else None

        if not start_point or not end_point:
            continue

        if QgsPointXY(start_point).compare(end_point, error_val):
            next_id = f_id
            break

    return next_id


def set_Attributes(source, sink, pntOrigin, 
                    KP_attr="kilo_post", KP_start_value=0, 
                    road_id=0, section_id=1, chnl_type=1, SN=9999, elv_dem=0.0,
                    error_val=0.000009):
    """Set KP attribute and road parameters for all segmented features."""
    feature_dic = {}
    for f in source.getFeatures():
        feature_dic[f.id()] = f

    expr = QgsExpression('line_interpolate_angle($geometry, $length / 2.0)')
    context = QgsExpressionContext()

    for f_id in feature_dic:
        feature = feature_dic[f_id]
        feature["road_id"] = road_id
        feature["section_id"] = section_id
        feature["chnl_type"] = chnl_type
        feature["SN"] = SN
        feature["elv_dem"] = elv_dem
        feature["length"] = feature.geometry().length()
        
        context.setFeature(feature)
        feature["axis_angle"] = expr.evaluate(context)
        
    next_id = -1
    KP_val = KP_start_value
    
    for f in source.getFeatures():
        f_geom = f.geometry()
        f_line = get_polyline_points(f_geom)
        start_point = f_line[0] if f_line else None

        if start_point and QgsPointXY(start_point).compare(QgsPointXY(pntOrigin), error_val):
            next_id = f.id()
            break
            
    if next_id == -1:
        for f_id, f in feature_dic.items():
            f[KP_attr] = KP_val
            sink.addFeature(f, QgsFeatureSink.FastInsert)
            try:
                length_val = float(f["length"])
            except Exception:
                length_val = 0.0
            KP_val = KP_val + round(length_val, 0)
        return
        
    while next_id != "No adjacent feature was found":
        feature = feature_dic[next_id]
        feature[KP_attr] = KP_val
        sink.addFeature(feature, QgsFeatureSink.FastInsert)
        try:
            length_val = float(feature["length"])
        except Exception:
            length_val = 0.0
            
        KP_val = KP_val + round(length_val, 0)
        next_id = find_nextLine(feature_dic, next_id, error_val)


class Road_Segmentation(QgsProcessingAlgorithm):

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterFeatureSource(
            'linelayer', self.tr('Single Line Layer'), types=[QgsProcessing.TypeVectorLine]))
        
        self.addParameter(QgsProcessingParameterNumber(
            'length', self.tr('Segment Length (m)'), type=QgsProcessingParameterNumber.Integer,
            minValue=0, defaultValue=100))
            
        self.addParameter(QgsProcessingParameterNumber(
            'startNumber', self.tr('Start Position / KP'), type=QgsProcessingParameterNumber.Integer,
            minValue=0, defaultValue=0))
            
        self.addParameter(QgsProcessingParameterNumber(
            'roadid', self.tr('Road ID'), type=QgsProcessingParameterNumber.Integer,
            minValue=0, maxValue=999999, defaultValue=0))
            
        self.addParameter(QgsProcessingParameterNumber(
            'sectionid', self.tr('Section ID'), type=QgsProcessingParameterNumber.Integer,
            minValue=0, maxValue=10000000, defaultValue=1))
            
        self.addParameter(QgsProcessingParameterNumber(
            'chnltype', self.tr('Channel / Road Type'), type=QgsProcessingParameterNumber.Integer,
            minValue=1, maxValue=100, defaultValue=1))
            
        self.addParameter(QgsProcessingParameterNumber(
            'SN', self.tr('SN (Serial Number)'), type=QgsProcessingParameterNumber.Integer,
            minValue=0, maxValue=999999, defaultValue=9999))
            
        self.addParameter(QgsProcessingParameterCrs(
            'target_crs', self.tr('Target CRS'), defaultValue='EPSG:32749'))

        self.addParameter(QgsProcessingParameterFeatureSink(
            'layername', self.tr('Output Layer Name')))
   
    def processAlgorithm(self, parameters, context, model_feedback):
        feedback = QgsProcessingMultiStepFeedback(14, model_feedback)
        results = {}
        outputs = {}

        source = self.parameterAsSource(parameters, 'linelayer', context)
        original_wkb_type = source.wkbType()
        end_point = get_endPoint(source)

        input_fields = source.fields().names()
        current_layer = parameters['linelayer']

        fields_to_add = [
            ('road_id', 0, 10, 0),
            ('kilo_post', 0, 10, 0),
            ('section_id', 0, 10, 0),
            ('chnl_type', 0, 10, 0),
            ('axis_angle', 1, 10, 7),
            ('SN', 0, 10, 0),
            ('elv_dem', 1, 10, 3),
            ('length', 1, 10, 3)
        ]

        for i, (f_name, f_type, f_len, f_prec) in enumerate(fields_to_add):
            if f_name not in input_fields:
                alg_params = {
                    'FIELD_LENGTH': f_len,
                    'FIELD_NAME': f_name,
                    'FIELD_PRECISION': f_prec,
                    'FIELD_TYPE': f_type,
                    'INPUT': current_layer,
                    'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
                }
                res = processing.run('native:addfieldtoattributestable', alg_params, context=context, feedback=feedback, is_child_algorithm=True)
                current_layer = res['OUTPUT']
            
            feedback.setCurrentStep(i + 1)
            if feedback.isCanceled():
                return {}

        target_crs = self.parameterAsCrs(parameters, 'target_crs', context)

        alg_params = {
            'INPUT': current_layer,
            'OPERATION': '',
            'TARGET_CRS': target_crs,
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['ReprojectLayer'] = processing.run('native:reprojectlayer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(10)
        if feedback.isCanceled():
            return {}

        alg_params = {
            'INPUT': outputs['ReprojectLayer']['OUTPUT'],
            'LENGTH': parameters['length'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['SplitLinesByMaximumLength'] = processing.run('native:splitlinesbylength', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(11)
        if feedback.isCanceled():
            return {}

        source = QgsProcessingUtils.mapLayerFromString(outputs['SplitLinesByMaximumLength']['OUTPUT'], context)
        (sink, dest_id) = self.parameterAsSink(parameters, 'layername',
                context, source.fields(), original_wkb_type, source.sourceCrs())

        KP_value = parameters['startNumber']
        road_id = parameters['roadid']
        section_id = parameters['sectionid']
        chnl_type = parameters['chnltype']
        sn_val = parameters['SN']

        set_Attributes(source=source, sink=sink, pntOrigin=end_point, 
            KP_attr="kilo_post", KP_start_value=KP_value, 
            road_id=road_id, section_id=section_id,
            chnl_type=chnl_type, SN=sn_val, error_val=0.000009)
        
        return {'layername': dest_id}

    def name(self):
        return 'road_segmentation'

    def displayName(self):
        return self.tr('Road Segmentation Integration')

    def group(self):
        return self.tr('Inventory')

    def groupId(self):
        return 'Inventory'

    def tr(self, string):
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return Road_Segmentation()
