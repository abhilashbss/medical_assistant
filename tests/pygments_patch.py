import pygments.unistring
if not hasattr(pygments.unistring, 'xid_start'):
    pygments.unistring.xid_start = r'[a-zA-Z_]'
if not hasattr(pygments.unistring, 'xid_continue'):
    pygments.unistring.xid_continue = r'[a-zA-Z0-9_]'
