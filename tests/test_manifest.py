def test_discovery():
    from npe2 import PluginManager
    pm = PluginManager.instance()
    pm.discover()
    manifest = pm.get_manifest("napari-grid-witness")
    assert manifest.display_name == "Grid Witness"
    assert manifest.contributions.widgets[0].command == "napari-grid-witness.measure"
    assert manifest.contributions.sample_data[0].key == "bent"
