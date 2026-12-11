"""
Model exported as python.
Name : Road2Segment_setFilePath
Group : Road2Segment
With QGIS : 32216
"""

from PyQt5.QtCore import *
from qgis.gui import *
from qgis.PyQt.QtCore import QCoreApplication, QVariant
from .DM_SubRoutines import *

from qgis.core import (QgsProcessing,
                       QgsProcessingAlgorithm,
                       QgsProcessingMultiStepFeedback,
                       QgsProcessingParameterVectorLayer,
                       QgsProject,
                       QgsProcessingParameterFile,
                       QgsProcessingUtils,
                       QgsProcessingParameterEnum)
from qgis import processing

folder_dic = {'.pdf': 'report', '.dwg': 'drawing', '.jpg': 'photo', '.doc': "doc", '.docx': 'doc',
              '.xls': 'table', '.xlsx': 'table', '.csv': 'table', 'else': 'other'}

import os
import shutil
import datetime

def copy_renamedFile(file_path: str, output_folder: str):
    """
    Copy the file at the given path to the specified output folder and rename it with a serial number.
    
    Args:
        file_path (str): The path to the file to be copied.
        new_name (str): The file name of the copied file which will be stored in designated folder.
    """
    # Extract the file name from the file path
    file_name = os.path.basename(file_path)
    ext_name = os.path.splitext(file_path)[-1]
    
    current_path = QgsProject.instance().absolutePath()
    os.chdir(current_path)
    # Construct the output path
    output_folder = os.path.join(current_path, folder_dic[ext_name.lower()])

    # Generate a serial number for the new file name    
    serial_number = len(os.listdir(output_folder)) + 1
    
    # Create the new file name with the serial number
    dt_today = datetime.datetime.now()
    new_name = "{:0=4}{:0=2}{:0=2}_{:0=3}{}{}".format(dt_today.year, dt_today.month, dt_today.day, serial_number, folder_dic[ext_name.lower()], ext_name)
    output_path = os.path.join(output_folder, new_name)
    
    # print("file_path:{}, new_name:{}, ext_name:{}, output_path:{}".format(file_path, new_name, ext_name, output_path))
    # Copy the file to the output folder
    shutil.copy2(file_path, output_path)
    
    return new_name


class Road2Segment_setFilePath(QgsProcessingAlgorithm):
    INPUT = "INPUT"
    OUTPUT = "OUTPUT"

    def initAlgorithm(self, config=None):
        self.addParameter(QgsProcessingParameterVectorLayer(self.INPUT, self.tr('Data Layer'), defaultValue=None))
        # self.addParameterAsSource(QgsProcessingParameterVectorLayer(self.INPUT, self.tr('Data Layer'), defaultValue=None, types=[QgsProcessing.TypeVectorAnyGeometry]))

        self.addParameter(QgsProcessingParameterFile('filepath', 'File path', behavior=QgsProcessingParameterFile.File, fileFilter='All Files (*.*)', defaultValue=None))


    def processAlgorithm(self, parameters, context, model_feedback):
        # Use a multi-step feedback, so that individual child algorithm progress reports are adjusted for the
        # overall progress through the model
        feedback = QgsProcessingMultiStepFeedback(8, model_feedback)
        results = {}
        outputs = {}
        selected_IDs = []

        source = QgsProcessingUtils.mapLayerFromString(parameters['any_layer'], context)
        selected_IDs = get_SelectedFeatureIDs(source)
        
        # check fields
        if isAttr_Exist(source, attr_name='file_name'):
            file_name = copy_renamedFile(parameters['filepath'], folder_list[parameters['category']])
            
            update_Attr(input_layer=source, feature_ids=selected_IDs, attr_name='file_name', attr_val=file_name)
            update_Attr(input_layer=source, feature_ids=selected_IDs, attr_name='path_folder', attr_val=folder_list[parameters['category']])
            
            return results

        # Add field "path_folder" to attributes table
        alg_params = {
            'FIELD_LENGTH': 255,
            'FIELD_NAME': 'path_folder',
            'FIELD_PRECISION': 0,
            'FIELD_TYPE': 2,  # String
            'INPUT': parameters['any_layer'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['AddFieldPath_folderToAttributesTable'] = processing.run('native:addfieldtoattributestable', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(6)
        if feedback.isCanceled():
            return {}

        # Add field "file_name" to attributes table
        alg_params = {
            'FIELD_LENGTH': 255,
            'FIELD_NAME': 'file_name',
            'FIELD_PRECISION': 0,
            'FIELD_TYPE': 2,  # String
            'INPUT': outputs['AddFieldPath_folderToAttributesTable']['OUTPUT'],
            'OUTPUT': QgsProcessing.TEMPORARY_OUTPUT
        }
        outputs['AddFieldFile_nameToAttributesTable'] = processing.run('native:addfieldtoattributestable', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        feedback.setCurrentStep(7)
        if feedback.isCanceled():
            return {}

        layer_attrAdded = QgsProcessingUtils.mapLayerFromString(outputs['AddFieldFile_nameToAttributesTable']['OUTPUT'], context)

        file_name = copy_renamedFile(parameters['filepath'], folder_list[parameters['category']])

        update_Attr(input_layer=layer_attrAdded, feature_ids=selected_IDs, attr_name='file_name', attr_val=file_name)
        update_Attr(input_layer=layer_attrAdded, feature_ids=selected_IDs, attr_name='path_folder', attr_val=folder_list[parameters['category']])

        # Load layer into project
        alg_params = {
            'INPUT': layer_attrAdded.name(),
            'NAME': 'Output'
        }
        outputs['LoadLayerIntoProject'] = processing.run('native:loadlayer', alg_params, context=context, feedback=feedback, is_child_algorithm=True)

        return results

    def name(self):
        return 'Set file path (point)'

    def displayName(self):
        return self.tr(self. name())

    def group(self):
        return self.tr(self.groupId())

    def groupId(self):
        return 'Report'

    def tr(self, string):
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return Road2Segment_setFilePath()
