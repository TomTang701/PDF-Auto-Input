

def fresh_app(root):
    """Each real-Tk test gets unrelated temporary local preferences."""
    from tempfile import TemporaryDirectory
    from pathlib import Path
    from app import Application
    from workbench import Preferences
    temp=TemporaryDirectory()
    try:app=Application(root,Preferences(Path(temp.name)/"prefs.json"))
    except BaseException:temp.cleanup();raise
    app._test_preferences_temp=temp
    return app
