import logging
from pathlib import Path
import commentjson

from design import Design
from plot import plot_vessel_layup

# Setup logging
logging.basicConfig(level=logging.INFO)

def main():
    # Load config
    config_path = Path("settings.json")
    with open(config_path, "r", encoding="utf-8") as f:
        config = commentjson.load(f)

    # Dummy objects for required arguments
    class Material:
        def __init__(self, config):
            # Minimal composite_virgin object
            class CompositeVirgin:
                pass
            self.composite_virgin = CompositeVirgin()
            mat = config["material"]
            for k, v in mat.items():
                setattr(self.composite_virgin, k, v)

    # Minimal folder_paths
    folder_paths = {
        "result_plot_design": Path(".") / "plot",
        "database_design_vessel_geometry": Path(".") / "import",
        "result_export_design_layup_interp": Path(".") / "export" / "layup" / "interp",
        "result_export_design_layup_raw": Path(".") / "export" / "layup" / "raw",
        "result_export_design_vessel_properties": Path(".") / "export" / "vessel_properties",
        "result_export_design_analysis_details": Path(".") / "export" / "vessel_properties",
    }

    # Minimal plot_content and plot_content_generic
    plot_content = {
        "layup": True,
    }
    plot_content_generic = {
        "plot_format": ["png"]
    }

    variation_name = "default"

    # Run design
    design = Design()
    design.define(config)
    material = Material(config)
    design.run(variation_name, folder_paths, material=material)

    design.export(folder_paths, variation_name)

    # Plot vessel layup
    plot_vessel_layup(design, folder_paths, plot_content, plot_content_generic, variation_name)

if __name__ == "__main__":
    main()
