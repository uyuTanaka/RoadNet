# -*- coding: utf-8 -*-

"""
***************************************************************************
*                                                                         *
*   This program is free software; you can redistribute it and/or modify  *
*   it under the terms of the GNU General Public License as published by  *
*   the Free Software Foundation; either version 2 of the License, or     *
*   (at your option) any later version.                                   *
*                                                                         *
***************************************************************************
"""

import os
import shutil
import datetime
import time

# from PIL import Image
from qgis.PyQt.QtCore import QCoreApplication, QVariant
from qgis.core import (QgsProcessing,
                       QgsFeatureSink,
                       QgsProcessingAlgorithm,
                       QgsProcessingParameterVectorLayer,
                       QgsProcessingParameterFeatureSink,
                       QgsProcessingException,
                       QgsMessageLog,
                       QgsProject,
                       QgsField,
                       QgsFields)
from qgis import processing

from .DM_SubRoutines import *

folder_dic = {'.pdf': 'report', '.dwg': 'drawing', '.jpg': 'photo', '.doc': "doc", '.docx': 'doc',
              '.xls': 'table', '.xlsx': 'table', '.csv': 'table', '.ppt': 'slide', '.pptx': 'slide', 'else': 'other'}


class Photo2Compact_fromPhoto(QgsProcessingAlgorithm):
    """
    This is an example algorithm that takes a vector layer and
    creates a new identical one.

    It is meant to be used as an example of how to create your own
    algorithms and explain methods and variables used to do it. An
    algorithm like this will be available in all elements, and there
    is not need for additional work.

    All Processing algorithms should extend the QgsProcessingAlgorithm
    class.
    """

    # Constants used to refer to parameters and outputs. They will be
    # used when calling the algorithm from another algorithm, or when
    # calling from the QGIS console.

    OUTPUT = 'OUTPUT'
    INPUT = 'INPUT'

    def initAlgorithm(self, config=None):
        """
        Here we define the inputs and output of the algorithm, along
        with some other properties.
        """

        # We add the input vector features source. It can have any kind of
        # geometry.
        self.addParameter(
            QgsProcessingParameterVectorLayer(
                self.INPUT,
                self.tr('Input (geo-tagged photo) layer'),
                [QgsProcessing.TypeVectorAnyGeometry]
            )
        )

        # We add a feature sink in which to store our processed features (this
        # usually takes the form of a newly created vector layer when the
        # algorithm is run in QGIS).
        self.addParameter(
            QgsProcessingParameterFeatureSink(
                self.OUTPUT,
                self.tr('Output layer')
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        """
        Here is where the processing itself takes place.
        """

        # Retrieve the feature source and sink.
        # The 'dest_id' variable is used
        # to uniquely identify the feature sink, and must be included in the
        # dictionary returned by the processAlgorithm function.
        source = self.parameterAsVectorLayer(parameters, self.INPUT, context)

        # Compute the number of steps to display within the progress bar and
        # get features from source
        total = 100.0 / source.featureCount() if source.featureCount() else 0
        features = source.getFeatures()

        # Get the field index of the "photo" attribute
        fields = source.fields()
        filepath_index = fields.indexFromName('photo')
        # Check if the "photo" attribute exists
        if filepath_index == -1:
            raise QgsProcessingException("Attribute 'photo' does not exist in the input layer.")

        # Get the field index of the "file_name" attribute
        filePath_index = fields.indexFromName('file_name')
        folderPath_index = fields.indexFromName('path_folder')

        if filePath_index == -1:
            # If "file_name" attribute doesn't exist, create a new field
            fields.append(QgsField('file_name', QVariant.String))
            filePath_index = fields.indexFromName('file_name')
        
        if folderPath_index == -1:
            # If "path_folder" attribute doesn't exist, create a new field
            fields.append(QgsField('path_folder', QVariant.String))
            folderPath_index = fields.indexFromName('path_folder')

        (sink, dest_id) = self.parameterAsSink(
            parameters,
            self.OUTPUT,
            context,
            fields,
            source.wkbType(),
            source.sourceCrs()
            )


        # source.startEditing()
        keys_folder = folder_dic.keys()

        for feature in source.getFeatures():
            # set file path and folder path in attribute, then update attribute
            file_path = feature['photo']
            road_id = feature['road_id']

            output_path, copy_fileName, ext_name = copy_renamedFile(file_path, road_id)
            # copy file from original path to dedicated path
            if os.path.isfile(file_path):

                try:
                    shutil.copy2(src=file_path, dst=output_path)

                except Exception as e:
                    # Log any errors that occur during the copying process
                    QgsMessageLog.logMessage(str(e), 'PluginName', QgsMessageLog.CRITICAL)            

                feature.setAttribute(filePath_index, copy_fileName)

                if ext_name.lower() in keys_folder:
                    feature.setAttribute(folderPath_index, folder_dic[ext_name.lower()])
                else:
                    feature.setAttribute(folderPath_index, folder_dic['else'])
                # source.updateFeature(feature)
                sink.addFeature(feature, QgsFeatureSink.FastInsert)
            else:
                print(output_path)

        # Return the results of the algorithm.
        return {self.OUTPUT: dest_id}

    def name(self):
        """
        Returns the algorithm name, used for identifying the algorithm. This
        string should be fixed for the algorithm, and must not be localised.
            The name should be unique within each provider. Names should contain
        lowercase alphanumeric characters only and no spaces or other
        formatting characters.
        """
        return 'copy photo'

    def displayName(self):
        """
        Returns the translated algorithm name, which should be used for any
        user-visible display of the algorithm name.
        """
        return self.tr(self.name())

    def group(self):
        """
        Returns the name of the group this algorithm belongs to. This string
        should be localised.
        """
        return self.tr(self.groupId())

    def groupId(self):
        """
        Returns the unique ID of the group this algorithm belongs to. This
        string should be fixed for the algorithm, and must not be localised.
        The group id should be unique within each provider. Group id should
        contain lowercase alphanumeric characters only and no spaces or other
        formatting characters.
        """
        return 'Report'

    def tr(self, string):
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return Photo2Compact_fromPhoto()

