{
    'name': 'Inventory report Custom',
    'summary': """Inventory report Custom""",
    'version': '0.0.1',
    'author': 'Wiza',
    'description': """Inherit Inventory Report""",
    'depends': ['base','stock'],
    'data': [
        'views/inventory_view.xml'
    ],
    'installable': True,
    'auto_install': False,
    'application': True
}