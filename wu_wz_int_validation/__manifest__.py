{
    'name': 'WU Internal Validation',
    'summary': """Menu baru untuk Prevent Internal Transfer""",
    'version': '0.0.1',
    'author': '',
    'description': """Menu baru untuk Prevent Internal Transfer""",
    'depends': ['base','stock','nurosoft_wu_return_do','nurosoft_wu_transfer_company'],
    'data': [
        'views/wu_int_prevent_view.xml'
    ],
    'installable': True,
    'auto_install': False,
    'application': True
}