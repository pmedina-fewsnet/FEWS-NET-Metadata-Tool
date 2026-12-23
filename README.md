# FEWS NET Administrative Boundary Metadata Tool

![Python](https://img.shields.io/badge/Python-3.9%2B-blue)
![ArcGIS Pro](https://img.shields.io/badge/ArcGIS%20Pro-3.0%2B-green)

An automated Python Toolbox (`.pyt`) designed for ArcGIS Pro to extract, standardize, impute, and export metadata for FEWS NET Administrative Boundary datasets before public release or archiving.

## Table of Contents

- [FEWS NET Administrative Boundary Metadata Tool](#fews-net-administrative-boundary-metadata-tool)
  - [Table of Contents](#table-of-contents)
  - [Overview](#overview)
    - [Key Features](#key-features)
  - [Repository Structure](#repository-structure)
  - [Installation \& Setup](#installation--setup)
    - [Prerequisites](#prerequisites)
    - [Setup Instructions](#setup-instructions)
  - [User Guide (ArcGIS Pro UI)](#user-guide-arcgis-pro-ui)
  - [Input Parameters Reference](#input-parameters-reference)
  - [Programmatic Usage (Python / arcpy)](#programmatic-usage-python--arcpy)
  - [Configuration \& Customization](#configuration--customization)
  - [Troubleshooting \& FAQs](#troubleshooting--faqs)
  - [Credits \& Support](#credits--support)

## Overview

The FEWS Metadata Tool streamlines the metadata creation workflow for FEWS NET administrative shapefiles. It automatically inspects shapefile directories, detects administrative hierarchy levels, applies institutional default metadata values, and updates sidecar XML/markdown metadata files.

### Key Features

- **Auto-Detection:** Automatically scans shapefiles to identify administrative levels (e.g., `ADMIN1`, `ADMIN2`).
- **Template Imputation:** Pre-populates common metadata fields using a configurable `config/defaults.json` file.
- **ArcGIS Pro Integration:** Native Geoprocessing interface with multi-line text input fields and custom data tables.
- **Standardized Export:** Outputs standardized summary metadata tables and XML descriptors ready for publishing.

## Repository Structure

```text
FEWSMetadata/
├── .gitignore                 # Prevents tracking cache, notebooks, and temporary files
├── README.md                  # Main project documentation
├── config/                    # Application Configurations & Schemas
│   ├── defaults.json          # Default parameters for tool initialization
│   ├── attribute_table.json   # Attribute schema definitions
│   └── languages.json         # Language lookup tables
├── src/                       # Source Code & ArcGIS Python Toolbox
│   ├── FEWSMetadata.pyt       # ArcGIS Pro Python Toolbox entry point
│   ├── FEWSMetadata.pyt.xml   # Toolbox-level metadata
│   ├── FEWSMetadata.Tool.pyt.xml # Dialog tooltips & parameter descriptions
│   ├── core.py                # Core metadata processing & exporter engine
│   └── utils.py               # Helper functions (dict builders, XML utilities)
├── templates/                 # Static Output Templates
│   └── README_template.md     # Standard template for generated dataset READMEs
├── tests/                     # Developer Testing
│   └── test_arcpy_tool.ipynb  # Jupyter Notebook for testing arcpy execution
└── sample_data/               # Local testing datasets (not included in production)
    ├── name-changes-af.csv
    └── name-changes.csv
```

## Installation & Setup

### Prerequisites

- **ArcGIS Pro 3.0+** (with default Python 3 environment active)
- **ArcPy library** (included with ArcGIS Pro)

### Setup Instructions

1. **Open ArcGIS Pro:**
   - Launch ArcGIS Pro and open your project.
   - In the **Catalog Pane** (`View` -> `Catalog Pane`), right-click on **Toolboxes** and select **Add Toolbox**.
   - Browse to `FEWSMetadata/src/FEWSMetadata.pyt` and click **OK**.

## User Guide (ArcGIS Pro UI)

Follow these steps to generate metadata for a validated administrative shapefile set:

1. Locate **FEWS Metadata Tool** under the added toolbox in the Catalog Pane and double-click to open it.
2. **Select Directory:** Browse to the **Validated shapefiles directory** containing your target shapefiles.
   - *Note:* The tool will automatically parse the folder, auto-detect administrative levels present, and populate the Dataset Title, Dataset ID, and default text fields.
3. **Verify Administrative Levels:** Review the **Administrative level names** table. Enter the official national designations for each level (e.g., Level 1 = Province, Level 2 = District).
4. **Fill Source & Lineage Details:**
   - Enter details for **Original Data Producer**, **Source Dataset**, **Source publication date**, and **Acquisition method**.
   - Fill in optional fields if applicable (**Dataset expansion**, **Geometry Updates**, **Name change table**, **Additional Standardization**).
5. **Execute Tool:** Click **Run**.
   - Output logs will be visible in the Geoprocessing execution messages.
   - Generated metadata files will be saved directly into your specified shapefile directory.

## Input Parameters Reference

| Parameter Display Name | Direction | Type | Description |
| :--- | :--- | :--- | :--- |
| **Dataset Title** | Input | Required | Full title of the administrative boundary dataset (e.g., *Afghanistan Administrative Boundaries 2024*). |
| **Validated shapefiles directory** | Input | Required | Path to directory containing validated ADMIN shapefiles. |
| **Dataset ID** | Input | Required | Unique FEWS NET identifier (e.g., `AF_ADMIN_2024`). |
| **Dataset Version Number** | Input | Required | Version tag for the dataset release (e.g., `1.0`, `2.1`). |
| **Publication date** | Input | Required | Official release date for the FEWS NET dataset package. |
| **Description** | Input | Required | Comprehensive summary describing geographic coverage and dataset overview. |
| **Purpose** | Input | Required | Short summary explaining why the dataset was created and its intended application. |
| **Original Data Producer** | Input | Required | Primary agency or provider that created the original source data. |
| **Source Dataset** | Input | Required | Name or title of the original source dataset. |
| **Source publication date** | Input | Required | Publication or release date of the original source dataset. |
| **Acquisition method** | Input | Required | Method used to obtain source data (e.g., *Direct download from official portal*). |
| **Administrative level names** | Input | Required | Table mapping admin levels (`ADMIN1`, `ADMIN2`) to official national terms (`Province`, `District`). |
| **Dataset expansion** | Input | Optional | Notes on newly recognized units, added spatial coverage, or admin splits. |
| **Geometry Updates** | Input | Optional | Summary of spatial edits, topological fixes, or boundary adjustments made. |
| **Name change table** | Input | Optional | Path to reference table (`.csv`) tracking name changes or reassignments. |
| **Additional Standardization** | Input | Optional | Notes on attribute schema normalization, field renaming, or UTF-8 fixes applied. |
| **QA/QC Procedures** | Input | Required | Summary of quality control checks performed (e.g., topology validation, ISO verification). |
| **Citation** | Input | Required | Preferred bibliographic citation format for referencing this dataset. |

## Programmatic Usage (Python / arcpy)

You can run this tool in automated Python pipelines or batch scripts without opening the ArcGIS Pro GUI:

```python
import arcpy

# 1. Import the Python Toolbox
arcpy.ImportToolbox(r"C:/FEWSMetadata/src/FEWSMetadata.pyt")  # Change to your dir

# 2. Define parameters
shapefile_dir = r"C:/FEWSNET/Data/AF_2024_Shapefiles"
admin_levels = [["ADMIN1", "Province"], ["ADMIN2", "District"]]

# 3. Execute the tool
arcpy.fews_metadata.Tool(
    dataset_title="Afghanistan Administrative Boundaries 2024",
    shapefile_directory=shapefile_dir,
    dataset_id="AFG_ADMIN_2024",
    dataset_version="1.0",
    publication_date="2026-08-31",
    abstract="Standardized administrative boundaries (Admin 1 & 2) for Afghanistan.",
    purpose="FEWS NET food security analysis and mapping.",
    original_data_producer="Central Statistics Organization (CSO)",
    source_dataset="Afghanistan Boundary Layer 2023",
    source_date="2023-12-15",
    acquisition_method="Direct download from national spatial data portal",
    admin_level_names=admin_levels,
    qa_qc_procedures="Topology checked for overlaps and gaps. Geometry repaired.",
    citation="FEWS NET. Afghanistan Administrative Boundaries 2024. Released August 2026."
)
```

## Configuration & Customization

Default values pre-populated by the tool UI are stored in `config/defaults.json`. You can modify this file to update institutional defaults:

```json
{
  "overview": {
    "abstract": "Default FEWS NET abstract description.",
    "purpose": "Administrative boundary metadata extraction."
  },
  "processing": {
    "qa_qc_procedures": "Standard FEWS NET QA/QC pipeline.",
    "geometry_updates": "None"
  },
  "file_name_constructors": {
    "title": "{country} Administrative Boundaries {year}",
    "dataset_id": "{CC}_ADMIN_{YYYY}"
  }
}
```

## Troubleshooting & FAQs

**Q: Parameter descriptions/tooltips are missing in ArcGIS Pro.**
- **Fix:** Ensure `FEWSMetadata.Tool.pyt.xml` and `FEWSMetadata.pyt.xml` reside in the same `src/` directory as `FEWSMetadata.pyt`. Right-click the toolbox in the Catalog Pane and select **Refresh**.

**Q: The tool fails with "Failed to import core modules".**
- **Fix:** Verify that `core.py` and `utils.py` are located inside `src/`. Do not rename `core.py` back to `FEWSMetadata.py`, as this causes module name collisions.

## Credits & Support

Developed for the **Famine Early Warning Systems Network (FEWS NET) Data Team**.