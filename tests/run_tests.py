import sys
import pygments.unistring

# Patch pygments for Python 3.14 compatibility
if not hasattr(pygments.unistring, 'xid_start'):
    pygments.unistring.xid_start = r'[a-zA-Z_]'
if not hasattr(pygments.unistring, 'xid_continue'):
    pygments.unistring.xid_continue = r'[a-zA-Z0-9_]'

import pytest
sys.exit(pytest.main(sys.argv[1:]))
