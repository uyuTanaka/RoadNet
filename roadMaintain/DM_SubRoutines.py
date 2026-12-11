

import os
import shutil
import datetime
# from PIL import Image

from qgis.core import (QgsProcessing,
                       QgsProcessingException,
                       QgsProcessingAlgorithm,
                       QgsProcessingMultiStepFeedback,
                       QgsProcessingParameterVectorLayer,
                       QgsProcessingParameterMapLayer,
                       QgsProcessingParameterString,
                       QgsProcessingParameterNumber,
                       QgsProcessingParameterBoolean,
                       QgsProject,
                       QgsMessageLog,
                       QgsPointXY)
from qgis import processing

folder_dic = {'.pdf': 'report', '.dwg': 'drawing', '.jpg': 'photo', '.doc': "doc", '.docx': 'doc',
              '.xls': 'table', '.xlsx': 'table', '.csv': 'table', '.ppt': 'slide', '.pptx': 'slide', 'else': 'other'}


def update_Attr(input_layer_id, attr_name="road_id", attr_val=1, selectionOnly=True):
    """
    Set the input layer name,
    attribute name (default "road_id"),
    attr_val (the value to be set default; 1), and
    selectionOnly (if True only selected feature)
    returns: number of updated feature (integer) or "No adjacent feature was found" in string
""" 
    # print(type(input_layer_id), input_layer_id)
    # Get the input layer and its features
    input_layer = QgsProject.instance().mapLayer(input_layer_id)

    # initialization
    
    if selectionOnly:  # if flag is True, only target is selected features
        features = input_layer.selectedFeatures()

    else:
        features = input_layer.getFeatures()
    
    input_layer.startEditing()

    for feature in features:
        feature[attr_name] = attr_val
        input_layer.updateFeature(feature)

    # Save the changes to the input layer
    input_layer.commitChanges()
    # input_layer.stopEditing()

def compress_jpeg(file_path: str, quality: int):
    """
    Open a JPEG file and save it with increased compression quality.

    Args:
        file_path (str): The path to the JPEG file.
        quality (int): The desired compression quality (0-100).

    Returns:
        str: The path to the compressed JPEG file.
    """
    # Generate the output file path
    output_path = os.path.splitext(file_path)[0] + '_compressed.jpg'

    # Open the JPEG file and save it with increased compression quality
    from PIL import Image
    img = Image.open(file_path)
    img.save(output_path, 'JPEG', quality=quality, optimize=True)

    return output_path  

def copy_renamedFile(file_path: str, road_id: int):
    """
    Copy the file at the given path to the specified output folder and rename it with a serial number.
    
    Args:
        file_path (str): The path to the file to be copied.
    
    Returns:
        tuple: A tuple containing the path to copied file, new file name, and extension.
    """
    # Extract the file name from the file path
    file_name = os.path.basename(file_path)
    ext_name = os.path.splitext(file_name)[-1]
    key_array = folder_dic.keys()
    
    current_path = QgsProject.instance().absolutePath()
    os.chdir(current_path)

    if ext_name.lower() in key_array:
        # Construct the output path
        output_folder = os.path.join(current_path, folder_dic[ext_name.lower()])

        # Generate a serial number for the new file name    
        serial_number = len(os.listdir(output_folder)) + 1
        
    else:
        # Construct the output path
        output_folder = os.path.join(current_path, folder_dic["else"])

        # Generate a serial number for the new file name    
        serial_number = len(os.listdir(output_folder)) + 1
        
    # Create the new file name with the serial number
    dt_today = datetime.datetime.now()
    new_name = "{:0=5}_{:0=4}{:0=2}{:0=2}_{:0=4}{}".format(road_id, dt_today.year, dt_today.month, dt_today.day, serial_number, ext_name)
    output_path = os.path.join(output_folder, new_name)

    output_path.replace("\\", "/")

    # Copy the file to the output folder
    # try:
        # shutil.copy2(file_path, output_path)
        # compress_jpeg(output_path, 10)
        # image = Image.open(file_path)
        # image.save(fp=output_path, bitmap_format="JPEG", quality=10, optimize=True)
        # image.close()
    # except Exception as e:
        # QgsMessageLog.logMessage(str(e), 'PluginName', QgsMessageLog.CRITICAL)            
    
    return output_path, new_name, ext_name