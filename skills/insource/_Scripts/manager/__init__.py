"""manager.py split into a package.

The root ``manager.py`` remains the entry point and compatibility shim; this
package holds the implementation, one module per former section of the
monolith. Cross-module imports live at the bottom of each module so circular
references resolve at call time.
"""

from .audit import *  # noqa: F401,F403
from .cli import *  # noqa: F401,F403
from .collections import *  # noqa: F401,F403
from .compat import *  # noqa: F401,F403
from .constants import *  # noqa: F401,F403
from .copies import *  # noqa: F401,F403
from .deploy import *  # noqa: F401,F403
from .display import *  # noqa: F401,F403
from .git_history import *  # noqa: F401,F403
from .installs import *  # noqa: F401,F403
from .instructions import *  # noqa: F401,F403
from .interactive import *  # noqa: F401,F403
from .lint import *  # noqa: F401,F403
from .lockfile import *  # noqa: F401,F403
from .remotes import *  # noqa: F401,F403
from .skill_command import *  # noqa: F401,F403
from .skills import *  # noqa: F401,F403
from .specs import *  # noqa: F401,F403
from .store import *  # noqa: F401,F403
from .targets import *  # noqa: F401,F403
from .upstream import *  # noqa: F401,F403
from .versions import *  # noqa: F401,F403

from .cli import main  # noqa: F401
from .constants import __version__  # noqa: F401
from .interactive import _checklist_lines, _pick_checkbox, _questionary  # noqa: F401
