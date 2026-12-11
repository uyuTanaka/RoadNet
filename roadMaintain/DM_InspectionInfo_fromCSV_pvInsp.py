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
import csv
from qgis.PyQt.QtCore import QCoreApplication, QVariant
from qgis.core import (QgsProcessing,
                       QgsFeatureSink,
                       QgsProcessingException,
                       QgsProcessingAlgorithm,
                       QgsProcessingParameterBoolean,
                       QgsProcessingParameterFile,
                       QgsProcessingParameterFeatureSink,
                       QgsVectorLayer,
                       QgsFeature,
                       QgsFields, QgsField,
                       QgsCoordinateReferenceSystem,
                       QgsPointXY,
                       QgsGeometry,
                       QgsWkbTypes)
from qgis import processing


class InspectionInfo_fromCSV_pvInsp(QgsProcessingAlgorithm):
    """
    This is an algorithm that takes a csv file and
    creates a new line layer with IRI data.

    """

    # Constants used to refer to parameters and outputs. They will be
    # used when calling the algorithm from another algorithm, or when
    # calling from the QGIS console.

    INPUT = 'INPUT'
    OUTPUT = 'OUTPUT'

    def tr(self, string):
        """
        Returns a translatable string with the self.tr() function.
        """
        return QCoreApplication.translate('Processing', string)

    def createInstance(self):
        return InspectionInfo_fromCSV_pvInsp()


    def name(self):
        return 'Pavement Inspection (CSV file)'

    def displayName(self):
        return self.tr(self.name())

    def group(self):
        return self.tr(self.groupId())

    def groupId(self):
        return 'Inspection'


    def shortHelpString(self):
        """
        Returns a localised short helper string for the algorithm. This string
        should provide a basic description about what the algorithm does and the
        parameters and outputs associated with it..
        """
        return self.tr("Import inspection data from CSV file: Pavement Inspection")

    def initAlgorithm(self, config=None):
        """
        Here we define the inputs and output of the algorithm, along
        with some other properties.
        """

        # We add the input vector features source. It can have any kind of
        # geometry.
        self.addParameter(
            QgsProcessingParameterFile(
                self.INPUT,
                self.tr('Input csv file'),
                behavior=QgsProcessingParameterFile.File,
                fileFilter='CSV Files (*.csv)',
                defaultValue=None
            )
        )

        # We add a feature sink in which to store our processed features (this
        # usually takes the form of a newly created vector layer when the
        # algorithm is run in QGIS).
        self.addParameter(
            QgsProcessingParameterFeatureSink(
                name=self.OUTPUT,
                description=self.tr('Output layer'),
                type=QgsProcessing.TypeVectorLine
            )
        )

    def processAlgorithm(self, parameters, context, feedback):
        """
        Here is where the processing itself takes place.
        """

        # Retrieve the feature source and sink. The 'dest_id' variable is used
        # to uniquely identify the feature sink, and must be included in the
        # dictionary returned by the processAlgorithm function.
        input_file = self.parameterAsString(
            parameters,
            self.INPUT,
            context
        )

        # Read CSV file
        if not os.path.isfile(input_file):
            raise QgsProcessingException('Invalid input file path')
        
        with open(input_file) as f:
            csv_reader = csv.reader(f)
            csv_dic = {row[0]: row for row in csv_reader}

        csv_layer = QgsVectorLayer(input_file, 'csv_layer', 'ogr')
        if not csv_layer.isValid():
            raise QgsProcessingException('Failed to load input CSV file')

        fields = csv_layer.fields()
        fields.append(QgsField('tm_start', QVariant.String))
        fields.append(QgsField('tm_end', QVariant.String))
        fields.append(QgsField('sta_lat', QVariant.String))
        fields.append(QgsField('sta_lng', QVariant.String))
        fields.append(QgsField('end_lat', QVariant.String))
        fields.append(QgsField('end_lng', QVariant.String))
        fields.append(QgsField('sta_dist', QVariant.String))
        fields.append(QgsField('end_dist', QVariant.String))
        fields.append(QgsField('sta_cmt', QVariant.String))
        fields.append(QgsField('end_cmt', QVariant.String))
        fields.append(QgsField('eval', QVariant.String))

        (output_layer, out_str) = self.parameterAsSink(
            parameters, 
            self.OUTPUT, 
            context, 
            geometryType=QgsWkbTypes.LineString, 
            crs=QgsCoordinateReferenceSystem("EPSG:4326"),
            fields=fields)

        # Extract required fields
        # required_fields = ['interval_start_latitude', 'interval_start_longitude', 'interval_end_latitude', 'interval_end_longitude', 'roughness']
        required_fields = ['field_1', 'field_2', 'tm_start', 'tm_end', 'sta_lat', 'sta_lng', 'end_lat', 'end_lng', 'sta_dist', 'end_dist', 'sta_cmt', 'end_cmt', 'eval']

        lines = []
        # inspection_result = []
        csv_layer.selectAll()

        for feature in csv_layer.getFeatures():
            attrs = feature.attributes()
            # print(attrs)
            val1, val2 = attrs
            if int(val1) <= 4:
                continue
            else:
                val1, val2, val3, val4, lat1, lon1, lat2, lon2, *inspection_result = csv_dic[val1]

            if (lat1 == lat2) and (lon1 == lon2):
                lon1 = float(lon1) + 0.000001
                lat1 = float(lat1) + 0.000001
            line = QgsGeometry.fromPolylineXY([QgsPointXY(float(lon1), float(lat1)), QgsPointXY(float(lon2), float(lat2))])

            lines.append(QgsFeature(fields))
            lines[-1].setGeometry(line)
            for x in range(0, len(required_fields)):
                # print(csv_dic[val1][x], csv_dic[val1])
                lines[-1][x] = csv_dic[val1][x]

        # Copy the generated lines to the output layer
        output_layer.addFeatures(lines)
        # output_layer.dataProvider().addFeatures(lines)
        return {self.OUTPUT: out_str}
