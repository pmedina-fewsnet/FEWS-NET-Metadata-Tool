# Import libraries
import arcpy
import pandas as pd
import os
import json
import xml.etree.ElementTree as ET
from datetime import datetime


#============================================================================
# Function definitions
#============================================================================
def format_arcpy_date(param_obj):
    """Safely converts an arcpy GPDate parameter to YYYY-MM-DD format."""
    if not param_obj or not param_obj.value:
        return ""
    val = param_obj.value
    if isinstance(val, datetime):
        return val.strftime("%Y-%m-%d")
    try:
        return pd.to_datetime(val).strftime("%Y-%m-%d")
    except Exception:
        return str(val)


def build_user_dict(parameters):
    param_objs = {param.name: param for param in parameters}
    p_text = {param.name: param.valueAsText for param in parameters}

    admin_param = param_objs.get("admin_level_names")
    raw_admin_names = admin_param.values if admin_param and admin_param.values else []
    clean_admin_names = [row for row in raw_admin_names if row and row[0]]

    user_dict = {
        "identification": {
            "data_title": p_text.get("dataset_title"),
            "dataset_id": p_text.get("dataset_id"),
            "publication_date": format_arcpy_date(param_objs.get("publication_date")),
            "dataset_version": p_text.get("dataset_version")
        },
        "overview": {
            "abstract": p_text.get("abstract"),
            "purpose": p_text.get("purpose")
        },
        "sources": {
            "original_data_producer": p_text.get("original_data_producer"),
            "source_dataset": p_text.get("source_dataset"),
            "source_date": format_arcpy_date(param_objs.get("source_date")),
            "acquisition_method": p_text.get("acquisition_method")
        },
        "geography": {
            "admin_level_names": clean_admin_names,
            "dataset_expansion": p_text.get("dataset_expansion")
        },
        "processing": {
            "geometry_updates": p_text.get("geom_updates"),
            "name_change_table": (
                df_to_markdown(pd.read_csv(p_text["name_change_table"]))
                if p_text.get("name_change_table")
                else ""
            ),
            "additional_standardization": p_text.get("additional_standardization"),
            "qa_qc_procedures": p_text.get("qa_qc_procedures")
        },
        "usage": {
            "citation": p_text.get("citation")
        }
    }

    return user_dict
    
def df_to_markdown(df):
    headers = [str(col) for col in df.columns]
    matrix = df.astype(str).values.tolist()
    
    widths = [len(h) for h in headers]
    for row in matrix:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))
            
    header_row = "| " + " | ".join(h.ljust(widths[i]) for i, h in enumerate(headers)) + " |"
    sep_row = "| " + " | ".join("-" * widths[i] for i in range(len(headers))) + " |"
    body_rows = ["| " + " | ".join(str(cell).ljust(widths[i]) for i, cell in enumerate(row)) + " |" for row in matrix]
    
    return "\n".join([header_row, sep_row] + body_rows)

def get_boundary_hierarchy(admin_names, count_dic):
    if not admin_names or not count_dic:
        return ""
    
    clean_list = []
    for row in admin_names:
        if not row or not row[0]:
            continue
        
        level_code = str(row[0]).strip()
        feature_type = str(row[1]).strip() if len(row) > 1 and row[1] else ""
        feature_count = "N/A"
        
        # Match level code against shapefile names safely
        for shapefile, count in count_dic.items():
            if level_code.upper() in shapefile.upper():
                feature_count = count
                break  # Stop at first match to prevent duplicate appends
                
        clean_list.append([level_code, feature_type, feature_count])
        
    data = pd.DataFrame(
        data=clean_list, 
        columns=["Feature Level", "Feature Type", "Feature Count"]
    )
    return df_to_markdown(data)

def get_table_from_list(data, names, column):
    data = pd.DataFrame(list(zip(data, names)), columns=column)
    return df_to_markdown(data)

def update_tool_xml_metadata(pyt_path, tool_name, param_descriptions):
    """
    Programmatically creates/updates the tool's sidecar XML metadata file 
    to ensure parameter tooltips always display in ArcGIS Pro.
    """
    # ArcGIS Pro sidecar XML naming convention: ToolboxName.ToolName.pyt.xml
    xml_filename = f"{os.path.basename(pyt_path)}.{tool_name}.pyt.xml"
    xml_path = os.path.join(os.path.dirname(pyt_path), xml_filename)

    # Load existing XML or create a fresh structure
    if os.path.exists(xml_path):
        tree = ET.parse(xml_path)
        root = tree.getroot()
    else:
        root = ET.Element("metadata")
        tree = ET.ElementTree(root)

    # Ensure the <scriptExamples> and <tool> structure exists
    tool_node = root.find("tool")
    if tool_node is None:
        tool_node = ET.SubElement(root, "tool", name=tool_name, displayname=tool_name)

    parameters_node = tool_node.find("parameters")
    if parameters_node is None:
        parameters_node = ET.SubElement(tool_node, "parameters")

    # Update or add descriptions for each parameter
    for param_name, description in param_descriptions.items():
        # Find parameter node by name attribute
        param_node = parameters_node.find(f"./param[@name='{param_name}']")
        if param_node is None:
            param_node = ET.SubElement(parameters_node, "param", name=param_name)

        dialog_ref = param_node.find("dialogReference")
        if dialog_ref is None:
            dialog_ref = ET.SubElement(param_node, "dialogReference")

        # Set tooltip text (formatted inside HTML paragraph tags as required by Pro)
        dialog_ref.text = f"<p>{description}</p>"

    # Save XML formatted properly
    ET.indent(tree, space="  ")
    tree.write(xml_path, encoding="utf-8", xml_declaration=True)
