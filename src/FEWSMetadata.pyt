# -*- coding: utf-8 -*-
import os
import sys
import json
import arcpy

# Determine directory paths relative to src/ location
src_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.abspath(os.path.join(src_dir, ".."))

# Add src_dir to sys.path to ensure submodules import cleanly
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

# Load configuration from config/defaults.json
config_path = os.path.join(root_dir, "config", "defaults.json")
defaults_dict = {}

try:
    with open(config_path, "r", encoding="utf-8") as f:
        defaults_dict = json.load(f)
except Exception as e:
    arcpy.AddWarning(f"Could not load configuration file from {config_path}: {e}")

# Import local backend core and utility modules
import_error_message = None
FEWSMetadata = None
FEWSMetadataExporter = None

try:
    from core import FEWSMetadata, FEWSMetadataExporter
    from utils import build_user_dict, update_tool_xml_metadata
except Exception as e:
    import_error_message = f"Failed to import core modules: {e}"


class Toolbox(object):
    def __init__(self):
        self.label = "FEWSMetadata"
        self.alias = "fews_metadata"
        self.tools = [Tool]


class Tool(object):
    def __init__(self):
        self.label = "FEWS NET Metadata Tool"
        self.description = (
            "Extract and impute metadata before publishing an Administrative Boundary file."
        )
        self.canRunInBackground = True
        self.hasBeenProcessed = None

    def getParameterInfo(self):
        param_data_title = arcpy.Parameter(
            displayName="Dataset Title",
            name="dataset_title",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        param_shape_directory = arcpy.Parameter(
            displayName="Validated shapefiles directory",
            name="shapefile_directory",
            datatype="DEFolder",
            parameterType="Required",
            direction="Input",
        )
        param_dataset_id = arcpy.Parameter(
            displayName="Dataset ID",
            name="dataset_id",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        param_dataset_version = arcpy.Parameter(
            displayName="Dataset Version Number",
            name="dataset_version",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        param_pub_date = arcpy.Parameter(
            displayName="Publication date",
            name="publication_date",
            datatype="GPDate",
            parameterType="Required",
            direction="Input",
        )
        param_abstract = arcpy.Parameter(
            displayName="Description",
            name="abstract",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        param_purpose = arcpy.Parameter(
            displayName="Purpose",
            name="purpose",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        param_original_data_producer = arcpy.Parameter(
            displayName="Original Data Producer",
            name="original_data_producer",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        param_source_dataset = arcpy.Parameter(
            displayName="Source Dataset",
            name="source_dataset",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        param_source_date = arcpy.Parameter(
            displayName="Source publication date",
            name="source_date",
            datatype="GPDate",
            parameterType="Required",
            direction="Input",
        )
        param_acquisition_method = arcpy.Parameter(
            displayName="Acquisition method",
            name="acquisition_method",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        param_admin_level_names = arcpy.Parameter(
            displayName="Administrative level names",
            name="admin_level_names",
            datatype="GPValueTable",
            parameterType="Required",
            direction="Input",
        )
        param_dataset_expansion = arcpy.Parameter(
            displayName="Dataset expansion",
            name="dataset_expansion",
            datatype="GPString",
            parameterType="Optional",
            direction="Input",
        )
        param_geom_updates = arcpy.Parameter(
            displayName="Geometry Updates",
            name="geom_updates",
            datatype="GPString",
            parameterType="Optional",
            direction="Input",
        )
        param_name_change_table = arcpy.Parameter(
            displayName="Name change table",
            name="name_change_table",
            datatype="DEFile",
            parameterType="Optional",
            direction="Input",
        )
        param_additional_standardization = arcpy.Parameter(
            displayName="Additional Standardization",
            name="additional_standardization",
            datatype="GPString",
            parameterType="Optional",
            direction="Input",
        )
        param_qa_qc_procedures = arcpy.Parameter(
            displayName="QA/QC Procedures",
            name="qa_qc_procedures",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )
        citation = arcpy.Parameter(
            displayName="Citation",
            name="citation",
            datatype="GPString",
            parameterType="Required",
            direction="Input",
        )

        # Populate with default values from config/defaults.json if available
        if defaults_dict:
            if "overview" in defaults_dict:
                param_abstract.value = defaults_dict["overview"].get("abstract", "")
                param_purpose.value = defaults_dict["overview"].get("purpose", "")
            if "processing" in defaults_dict:
                param_qa_qc_procedures.value = defaults_dict["processing"].get(
                    "qa_qc_procedures", ""
                )
                param_geom_updates.value = defaults_dict["processing"].get(
                    "geometry_updates", ""
                )

        # Multi-line text box control CLSIDs
        multiline_clsid = "{E5456E51-0C41-4797-9EE4-5269820C6F0E}"
        param_abstract.controlCLSID = multiline_clsid
        param_purpose.controlCLSID = multiline_clsid
        param_dataset_expansion.controlCLSID = multiline_clsid
        param_additional_standardization.controlCLSID = multiline_clsid
        param_qa_qc_procedures.controlCLSID = multiline_clsid
        param_geom_updates.controlCLSID = multiline_clsid

        # Configure ValueTable for Admin levels
        param_admin_level_names.columns = [["GPString", "Level"], ["GPString", "Name"]]
        param_admin_level_names.value = arcpy.ValueTable(2)

        return [
            param_data_title,
            param_shape_directory,
            param_dataset_id,
            param_dataset_version,
            param_pub_date,
            param_abstract,
            param_purpose,
            param_original_data_producer,
            param_source_dataset,
            param_source_date,
            param_acquisition_method,
            param_admin_level_names,
            param_dataset_expansion,
            param_geom_updates,
            param_name_change_table,
            param_additional_standardization,
            param_qa_qc_procedures,
            citation,
        ]

    def isLicensed(self):
        return True

    def updateParameters(self, parameters):
        if import_error_message:
            return

        params = {p.name: p for p in parameters}
        shapefile_dir = params["shapefile_directory"]
        admin_names_param = params["admin_level_names"]
        data_title = params["dataset_title"]
        data_id = params["dataset_id"]

        if shapefile_dir.valueAsText and os.path.isdir(shapefile_dir.valueAsText):
            try:
                # Check for shapefiles in directory
                shps = [
                    f
                    for f in os.listdir(shapefile_dir.valueAsText)
                    if f.lower().endswith(".shp") and "ADMIN0" not in f
                ]

                if shps:
                    # Extract levels present in folder
                    levels = sorted(
                        list(set([f[3:9].upper() for f in shps if len(f) >= 9]))
                    )

                    # Extract current levels in control table
                    current_rows = admin_names_param.values or []
                    current_levels = [r[0] for r in current_rows if r and r[0]]

                    # Update table rows if levels change or table is empty
                    if current_levels != levels:
                        rows = [[lvl, ""] for lvl in levels]
                        admin_names_param.values = rows

                    # Auto-populate title and ID if unedited
                    if defaults_dict and "file_name_constructors" in defaults_dict:
                        constructors = defaults_dict["file_name_constructors"]
                        if not data_title.altered or not data_title.valueAsText:
                            dataset_title = constructors.get(
                                "title", ""
                            ).replace("{country}", shps[0][:2]).replace("{year}", shps[0][10:14])
                            data_title.value = dataset_title

                        if not data_id.altered or not data_id.valueAsText:
                            dataset_id = constructors.get(
                                "dataset_id", ""
                            ).replace("{CC}", shps[0][:2]).replace("{YYYY}", shps[0][10:14])
                            data_id.value = dataset_id

            except Exception as e:
                shapefile_dir.setWarningMessage(
                    f"Unable to read administrative levels: {e}"
                )
        else:
            if shapefile_dir.altered and not shapefile_dir.valueAsText:
                admin_names_param.values = None

    def updateMessages(self, parameters):
        if import_error_message:
            parameters[0].setErrorMessage(import_error_message)

    def execute(self, parameters, messages):
        if import_error_message or FEWSMetadata is None:
            arcpy.AddError(
                f"Cannot run tool because the backend module failed to import: {import_error_message}"
            )
            return

        params = {p.name: p for p in parameters}
        user_dict = build_user_dict(parameters)

        metadata = FEWSMetadata(metadata_version="1.0")
        metadata.get_defaults()

        shape_directory = params["shapefile_directory"].valueAsText
        metadata.ingest_shapefiles(shape_directory)
        metadata.update_user_data(user_dict)
        metadata.create_md_tables()

        exporter = FEWSMetadataExporter()
        exporter.export_all(metadata, shape_directory)