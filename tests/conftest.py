import os
import tempfile

# les tests ne touchent jamais au profil réel
os.environ['AMTU_HOME'] = tempfile.mkdtemp(prefix='amtu-test-')
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
