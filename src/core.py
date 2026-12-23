# -*- coding: utf-8 -*-
import os
import json
import arcpy
import pandas as pd
from datetime import datetime
from utils import df_to_markdown, get_boundary_hierarchy, get_table_from_list

# Directory Path Resolutions
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))               # Points to ...\src
ROOT_DIR = os.path.abspath(os.path.join(SCRIPT_DIR, ".."))            # Points to repository root
CONFIG_DIR = os.path.join(ROOT_DIR, "config")                          # Points to ...\config
TEMPLATES_DIR = os.path.join(ROOT_DIR, "templates")                    # Points to ...\templates


#============================================================================
# FEWS METADATA CLASSES
#============================================================================
class Identification:
    def __init__(self):
        self.data_title = None
        self.dataset_id = None
        self.data_tags = None
        self.dataset_version = None
        self.publication_date = None
        self.dataset_status = "Current" # TODO: Delete field
        self.update_frequency = "As needed" # TODO: Delete field
        self.identification_table = None

class Overview:
    def __init__(self):
        self.abstract = None
        self.purpose = None

class Sources:
    def __init__(self):
        self.original_data_producer = None
        self.source_dataset = None
        self.source_date = None
        self.acquisition_method = None

class Geography:
    def __init__(self):
        self.country_name = None
        self.admin_level_names = None
        self.admin_levels = None
        self.feature_count_total = None
        self.administrative_hierarchy_table = None
        self.bbox_west = None
        self.bbox_east = None
        self.bbox_north = None
        self.bbox_south = None
        self.crs_name = None
        self.epsg_code = None
        self.datum = None
        self.geometry_type = None
        self.dataset_expansion = None

class Processing:
    def __init__(self):
        self.geometry_updates = None
        self.name_change_table = None
        self.additional_standardization = None
        self.qa_qc_procedures = None

class Structure:
    def __init__(self):
        self.fnid_description = None
        self.place_name_standards = None
        self.attribute_dictionary = None

class Usage:
    def __init__(self):
        self.citation = None
        self.constraints = None
        self.custodian = None
        self.technical_contact = None

class MetadataInfo:
    def __init__(self, version):
        self.metadata_standard = None
        self.metadata_creation_date = datetime.today().strftime("%Y-%m-%d")
        self.metadata_version = version

class FEWSMetadata:
    def __init__(self, metadata_version="1.0"):
        self.identification = Identification()
        self.overview = Overview()
        self.sources = Sources()
        self.geography = Geography()
        self.processing = Processing()
        self.structure = Structure()
        self.usage = Usage()
        self.metadata_info = MetadataInfo(metadata_version)
         
    def update_metadata(self, dictionary):
        for category_name, attributes in dictionary.items():
            if hasattr(self, category_name):
                sub_object = getattr(self, category_name)
                for attr_name, value in attributes.items():
                    if hasattr(sub_object, attr_name):
                        setattr(sub_object, attr_name, value)

    def get_data_from_json(self, json_file):
        if os.path.exists(json_file):
            with open(json_file, "r", encoding="utf-8") as file:
                json_dic = json.load(file)
            self.update_metadata(json_dic) 

    def get_defaults(self):
        defaults = os.path.join(CONFIG_DIR, "defaults.json")
        self.get_data_from_json(defaults)
    
    def ingest_shapefiles(self, boundary_dir):
        shapefiles = sorted([
            f for f in os.listdir(boundary_dir) 
            if os.path.isfile(os.path.join(boundary_dir, f)) and f.endswith('.shp')
        ])
        
        if not shapefiles:
            raise ValueError(f"No shapefiles found in directory: {boundary_dir}")

        admin_0 = os.path.join(boundary_dir, shapefiles[0])
        desc = arcpy.Describe(admin_0)
        extent = desc.extent
        
        bbox_data = {
            "bbox_west": extent.XMin,
            "bbox_east": extent.XMax,
            "bbox_south": extent.YMin,
            "bbox_north": extent.YMax
        }
        
        spatial_ref = desc.spatialReference
        epsg = getattr(spatial_ref, "factoryCode", 0)
        crs = getattr(spatial_ref, "name", "Unknown")
        datum = getattr(spatial_ref, "datumName", "Unknown")
        geometry_type = desc.shapeType

        country_name = ""
        field_names = [f.name.upper() for f in arcpy.ListFields(admin_0)]
        if 'ADMIN0' in field_names:
            with arcpy.da.SearchCursor(admin_0, ['ADMIN0']) as cursor:
                for row in cursor:
                    country_name = row[0]
                    break

        admin_levels = []
        feature_counts = {}
        for shapefile in shapefiles:
            level = shapefile[3:9].upper()
            admin_levels.append(level)
            result = arcpy.management.GetCount(os.path.join(boundary_dir, shapefile))
            feature_counts[shapefile] = int(result[0])

        fields = arcpy.ListFields(os.path.join(boundary_dir, shapefiles[-1]))
        field_dic = {}
        for field in fields:
            if field.name not in ["FID", "Shape", "Shape_Leng", "Shape_Area"]:
                field_dic[field.name] = {"type": field.type, "length": field.length}

        # Initialize Dictionaries
        attr_dic, lang_dic, default_dict = {}, {}, {}
        
        # Load configuration files from config/ folder
        attr_path = os.path.join(CONFIG_DIR, "attribute_table.json")
        lang_path = os.path.join(CONFIG_DIR, "languages.json")
        default_path = os.path.join(CONFIG_DIR, "defaults.json")
        
        if os.path.exists(attr_path):
            with open(attr_path, "r", encoding="utf-8") as f:
                attr_dic = json.load(f)
                
        if os.path.exists(lang_path):
            with open(lang_path, "r", encoding="utf-8") as f:
                lang_dic = json.load(f)
                
        if os.path.exists(default_path):
            with open(default_path, "r", encoding="utf-8") as default_file:
                default_dict = json.load(default_file)

        # Safely extract tags with fallback
        raw_tags = default_dict.get("identification", {}).get("data_tags", "{country}")
        tags = raw_tags.replace("{country}", country_name)
        
        for key in field_dic.keys():
            if key[:5] != "ADMIN":
                field_dic[key]["Description"] = attr_dic.get(key, "No description available")
            else:
                lvl = key[5:6]
                lang_key = "EN" if len(key) == 6 else key[-2:]
                text = attr_dic.get("ADMIN_placeholder_en" if len(key) == 6 else "ADMIN_placeholder_non_en", "[LANGUAGE] Level [LEVEL]")
                lang = lang_dic.get(lang_key, lang_key)
                field_dic[key]["Description"] = text.replace("[LANGUAGE]", lang).replace("[LEVEL]", lvl)

        shapefile_data = {
            "identification": {
                "data_tags": tags
            },
            "geography": {
                "country_name": country_name,
                "admin_levels": admin_levels,
                "feature_count_total": feature_counts,
                "bbox_west": bbox_data["bbox_west"],
                "bbox_east": bbox_data["bbox_east"],
                "bbox_north": bbox_data["bbox_north"],
                "bbox_south": bbox_data["bbox_south"],
                "crs_name": crs,
                "epsg_code": epsg,
                "datum": datum,
                "geometry_type": geometry_type
            },
            "structure": {
                "attribute_dictionary": df_to_markdown(
                    pd.DataFrame.from_dict(field_dic, orient='index').reset_index().rename(
                        columns={'index': 'Field', 'type': 'Type', 'length': 'Length'}
                    )
                )
            }
        }

        self.update_metadata(shapefile_data)

    def update_user_data(self, dic):
        self.update_metadata(dic)
        hierarchy_table = get_boundary_hierarchy(self.geography.admin_level_names, self.geography.feature_count_total)
        self.geography.administrative_hierarchy_table = hierarchy_table

    def create_md_tables(self):
        ident_table_names = [k.replace("_", " ").title() for k in self.identification.__dict__.keys() if k != 'identification_table']
        ident_table_values = [self.identification.__dict__[k] for k in self.identification.__dict__.keys() if k != 'identification_table']
        spat_ref_values = [self.geography.__dict__[k] for k in ['crs_name', 'epsg_code', 'datum', 'geometry_type']]
        spat_ref_names = ['Coordinate Reference System (CRS)', 'EPSG Code', 'Datum', 'Geometry Type']
        bbox_values = [self.geography.__dict__[k] for k in ['bbox_west', 'bbox_east', 'bbox_south', 'bbox_north']]
        bbox_names = ['West', 'East', 'South', 'North']
        metadata_tab_names = ['Metadata Standard', 'Metadata Creation Date', 'Metadata Version']
        metadata_values = [self.metadata_info.__dict__[k] for k in ['metadata_standard', 'metadata_creation_date', 'metadata_version']]

        self.identification.identification_table = get_table_from_list(ident_table_names, ident_table_values, ["Field", "Value"])
        self.geography.spatial_reference_table = get_table_from_list(spat_ref_names, spat_ref_values, ["Field", "Value"])
        self.geography.bbox_table = get_table_from_list(bbox_names, bbox_values, ["Field", "Value"])
        self.metadata_info.metadata_info_table = get_table_from_list(metadata_tab_names, metadata_values, ["Field", "Value"])

#============================================================================
# FEWS METADATA EXPORTER
#============================================================================
class FEWSMetadataExporter:
    def flatten_metadata(self, metadata):
        values = {}
        for group_name, group in metadata.__dict__.items():
            if hasattr(group, "__dict__"):
                for attr_name, attr_val in group.__dict__.items():
                    # 1. Add prefixed key to avoid collisions
                    values[f"{group_name}_{attr_name}"] = attr_val if attr_val is not None else ""
                    
                    # 2. Add raw key if not already set by a primary group
                    if attr_name not in values or values[attr_name] in [None, ""]:
                        values[attr_name] = attr_val if attr_val is not None else ""
        return values

    def markdown(self, metadata, shapefile_directory):
        template_path = os.path.join(TEMPLATES_DIR, "README_template.md")
        if os.path.exists(template_path):
            with open(template_path, "r", encoding="utf-8") as file:
                template = file.read()
            
            flat_data = self.flatten_metadata(metadata)
            
            # Use safe formatting or str.format with flat_data
            try:
                rendered = template.format(**flat_data)
            except KeyError as e:
                # Fallback if template has missing placeholders
                arcpy.AddWarning(f"Missing placeholder in README_template.md: {e}")
                rendered = template
                
            with open(os.path.join(shapefile_directory, "README.md"), "w", encoding="utf-8") as file:
                file.write(rendered)

    def arcgis(self, metadata, shapefile_directory):
        arcpy_description = (
            (metadata.overview.abstract or "") + "\n\n" + 
            (metadata.processing.geometry_updates or "") + "\n\n" +
            (metadata.processing.qa_qc_procedures or "") + "\n\n" +
            ("Acquisition method: " + (metadata.sources.acquisition_method or "")) + "\n\n" +
            ("Source data release date: " + (metadata.sources.source_date or ""))
        )
        
        last_md = None
        if metadata.geography.feature_count_total:
            for shapefile in metadata.geography.feature_count_total.keys():
                file_path = os.path.join(shapefile_directory, shapefile)
                if os.path.exists(file_path):
                    tgt_item_md = arcpy.metadata.Metadata(file_path)
                    
                    if not tgt_item_md.isReadOnly:
                        # 1. Synchronize FIRST to extract intrinsic dataset properties
                        tgt_item_md.synchronize("OVERWRITE")
                        
                        # 2. Assign custom text properties AFTER synchronization
                        tgt_item_md.title = metadata.identification.data_title
                        tgt_item_md.tags = metadata.identification.data_tags
                        tgt_item_md.summary = metadata.overview.purpose
                        tgt_item_md.description = arcpy_description
                        tgt_item_md.credits = metadata.sources.original_data_producer
                        tgt_item_md.accessConstraints = metadata.usage.constraints
                        
                        # 3. Explicitly override extent
                        if None not in [
                            metadata.geography.bbox_west, 
                            metadata.geography.bbox_south, 
                            metadata.geography.bbox_east, 
                            metadata.geography.bbox_north
                        ]:
                            tgt_item_md.extent = arcpy.Extent(
                                float(metadata.geography.bbox_west),
                                float(metadata.geography.bbox_south),
                                float(metadata.geography.bbox_east),
                                float(metadata.geography.bbox_north)
                            )
                        
                        # 4. Save metadata back to sidecar .shp.xml file
                        tgt_item_md.save()
                        last_md = tgt_item_md
        
        return last_md

    def iso19115_3(self, metadata, arcpy_metadata, shapefile_directory):
        if arcpy_metadata is not None:
            iso_name = f"{metadata.identification.dataset_id}_ISO19115_3.xml"
            arcpy_metadata.exportMetadata(os.path.join(shapefile_directory, iso_name), "ISO19115_3")

    def export_all(self, metadata, out_dir):
        self.markdown(metadata, out_dir)
        arc_md = self.arcgis(metadata, out_dir)
        self.iso19115_3(metadata, arc_md, out_dir)
