"""Configuration py2app : lancer plutôt `tools/installer_app.sh`."""
import os

from setuptools import setup

setup(
    app=[os.path.abspath('main.py')],
    options={'py2app': {
        'iconfile': os.environ['AMTU_ICNS'],
        'plist': {
            'CFBundleName': 'AMTU',
            'CFBundleDisplayName': 'AMTU',
            'CFBundleIdentifier': 'io.github.d0d3.amtu',
            'NSDocumentsFolderUsageDescription': "AMTU lit son programme et vos musiques.",
            'NSDownloadsFolderUsageDescription': "AMTU met à jour les tags de vos MP3.",
        },
    }},
)
