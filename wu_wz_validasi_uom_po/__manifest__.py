{
    'name': 'Inherit DO from PO Custom',
    'summary': """Inherit DO from PO Custom""",
    'version': '0.0.1',
    'author': 'Wiza',
    'description': """Inherit DO from PO Custom""",
    'depends': ['stock','nurosoft_wu_return_do','nurosoft_wu_delivery'],
    'data': [
        'views/po_val_view.xml'
    ],
    'installable': True,
    'auto_install': False,
    'application': True
}