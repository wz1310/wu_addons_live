# from odoo import models, api, fields, _
# from odoo.tools.misc import format_date


# class report_account_aged_partner(models.AbstractModel):
#     _name = "wu.wz.inv.vs.scan"
#     _description = "Inventory VS Scan"
#     _inherit = 'account.report'

#     filter_date = {'mode': 'range', 'filter': 'today'}
#     filter_unfold_all = False
#     filter_partner = True
#     order_selected_column = {'default': 0}

#     def get_header(self, options):
#         cols_head = [
#             [
#                 {'name':''},
#                 {'name': _('INVENTORY'), 'colspan': 3,'style': 'text-align:center; white-space:nowrap;'},
#             ],
#             [
#                 {'name': '' ,'style': 'text-align:center; white-space:nowrap;'},
#                 {'name': _('SOURCE')},
#                 {'name': _('PRODUK')},
#                 {'name': _('QTY'), 'class': 'number'},
#                 ]
#         ]
#         return cols_head

#     @api.model
#     def _get_lines(self, options, line_id=None):
#         start_date = self._context['date_from']
#         end_date = self._context['date_to']
#         m_comp = None
#         partners = None
#         if len(options['partner_ids'])>1:
#             partners = "AND aml.partner_id in %s"%str(tuple(x for x in options['partner_ids']))
#         elif len(options['partner_ids'])==1:
#             partners = "AND aml.partner_id = %s"%str(options['partner_ids'][0])
#         else:
#             partners = "-- AND aml.partner_id = aml.partner_id"
#         if len(tuple(self.env.context['allowed_company_ids']))>1:
#             m_comp = "AND sp.company_id in %s" % str(tuple(self.env.context['allowed_company_ids']))
#         else:
#             m_comp = "AND sp.company_id = %s" % str(self.env.company.id)
#         sign = -1.0 if self.env.context.get('aged_balance') else 1.0
#         lines = []
#         account_types = [self.env.context.get('account_type')]
#         context = {'include_nullified_amount': True}
#         if line_id and 'partner_' in line_id:
#             # we only want to fetch data about this partner because we are expanding a line
#             partner_id_str = line_id.split('_')[1]
#             partners = "AND aml.partner_id = %s"%str(partner_id_str) if partner_id_str.isnumeric() else "AND aml.partner_id IS NULL"
#         # results, total, amls = self.env['report.account.report_agedpartnerbalance'].with_context(**context)._get_partner_move_lines(account_types, self._context['date_to'], 'posted', 30)
#         query = """
#         WITH qry AS(SELECT sp.id AS "id_sp",sp.name AS "source",spt.name AS "type_op",pp.barcode AS "barcode",sm.product_qty AS "qty" FROM stock_move sm
#         LEFT JOIN stock_picking sp ON sp.id = sm.picking_id
#         LEFT JOIN product_product pp ON pp.id = sm.product_id
#         LEFT JOIN product_template pt ON pt.id = pp.product_tmpl_id
#         LEFT JOIN stock_picking_type spt ON spt.id = sp.picking_type_id
#         WHERE
#         spt.code != 'mrp_operational'
#         AND sp.state = 'done'
#         AND sp.date_done::DATE BETWEEN %s AND %s
#         """+m_comp+"""
#         ORDER BY sp.name) SELECT * FROM qry
#         """
#         cr= self.env.cr
#         cr.execute(query,(str(start_date),str(end_date)))
#         results= cr.dictfetchall()
#         datax = []
#         for x in results:
#             x.update({'qts':1})
#             for y in range(int(x['qty'])):
#                 datax.append(x)
#         for values in datax:
#             vals = {
#                 'id': 'sp_%s' % (values['id_sp'],),
#                 'name': '',
#                 'level': 2,
#                 'columns': [
#                 {'name': values['source'],'style': 'text-align:center; white-space:nowrap;'},
#                 {'name': values['barcode'],'style': 'text-align:center; white-space:nowrap;'},
#                 {'name': int(values['qts']),'style': 'text-align:center; white-space:nowrap;'},
#                 ],
#                 'unfoldable': False
#             }
#             lines.append(vals)
#         return lines

from odoo import api, fields, models, tools, _
import logging
_logger = logging.getLogger(__name__)
import base64
from datetime import date
from io import BytesIO
from calendar import monthrange
from odoo.exceptions import ValidationError
from odoo.tools.misc import formatLang
from odoo.tools import format_date
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter

class WizardInvvsBarcodeReport(models.TransientModel):
    _name = 'inv.vs.scan.report'
    _description = 'Inventory Vs Barcode Report'

    f_date = fields.Date(string='From', required=True ,default=fields.Date.today())
    to_date = fields.Date(string='To', required=True,default=fields.Date.today())
    company_id = fields.Many2one('res.company',string='Company', default=lambda self: self.env.company)
    data_file = fields.Binary(string="File", readonly=True)
    customer_ids = fields.Many2many('res.partner', string="Customer")
    name = fields.Char(string="Filename", readonly=True)
    data = fields.Float(string="Data count :",readonly=True)
    
    @api.onchange('f_date','to_date')
    def onchange_todate(self):
        res = 0
        data_i = self._get_data_inventory()
        res = sum([x['qts'] for x in data_i])
        self.data = res
    
    def button_print(self):
        data_i = self._get_data_inventory()
        data_s = self._get_data_scan()
        full_data = data_i+data_s
        if not data_i and not data_s:
            raise ValidationError(_("Data Tidak ditemukan, Silahkan coba dengan Filter lainnya"))
        return self.generate_excel(data_i,data_s)

    def _get_data_inventory(self):
        # customer_filter = ""
        # if self.customer_ids:
        #     if len(self.customer_ids) == 1:
        #         data_tuple = "(%s)" % self.customer_ids.id
        #     else:
        #         data_tuple = tuple(self.customer_ids.ids)
        #     customer_filter = ("AND so.partner_id IN %s") % (str(data_tuple))
        res = self._get_line_i()
        return res

    def _get_data_scan(self):
        res = self._get_line_s()
        return res

    def generate_excel(self,data_i,data_s):
        """ Generate excel based from sale.order record. """
        fp = BytesIO()
        workbook = xlsxwriter.Workbook(fp)
        worksheet = workbook.add_worksheet()
        
        # ========== Format ==============
        header_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True})
        header_table.set_font_size(12)
        header_table.set_font_name('Times New Roman')
        header_partner_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'left','text_wrap':True})
        header_partner_table.set_font_size(10)
        header_partner_table.set_font_name('Times New Roman')

        body_table = workbook.add_format()
        body_table.set_align('left')
        body_table.set_align('vcenter')
        body_table.set_font_size(10)
        body_table.set_font_name('Times New Roman')

        body_right_table = workbook.add_format()
        body_right_table.set_align('right')
        body_right_table.set_align('vcenter')
        body_right_table.set_font_size(10)
        body_right_table.set_font_name('Times New Roman')
        body_right_table.set_num_format('#,##0.00')

        header_right_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True})
        header_right_table.set_align('right')
        header_right_table.set_align('vcenter')
        header_right_table.set_font_size(12)
        header_right_table.set_font_name('Times New Roman')
        header_right_table.set_num_format('#,##0.00')

        # ========== Header ==============
        worksheet.merge_range('A2:O2',self.company_id.name,header_table)
        worksheet.merge_range('A3:O3','Laporan Inventory Vs Scan Barcode ',header_table)
        worksheet.merge_range('A4:O4','Tanggal %s sampai %s'%(self.f_date.strftime("%d %b %Y"),self.to_date.strftime("%d %b %Y")),header_table)
        worksheet.merge_range('A7:C7','INVENTORY',header_table)
        worksheet.merge_range('E7:G7','NOT IN INVENTORY',header_table)
        worksheet.merge_range('I7:K7','NOT IN SCAN',header_table)
        worksheet.merge_range('M7:O7','SCAN',header_table)

        # worksheet.merge_range('B6:G6', 'No. Pesanan',header_table)
        # worksheet.write('C7', 'Tgl Pesan',header_table)
        # worksheet.merge_range('E7:G7', 'Deskripsi Barang',header_table)
        # worksheet.write('I7', 'Qty. Pesan',header_table)
        # worksheet.write('K7', 'Harga Satuan',header_table)
        # worksheet.write('M7', 'Total Qty. Diterima',header_table)
        # worksheet.write('O7', 'Saldo Qty.',header_table)
        # worksheet.merge_range('Q7:R7', 'Status Pesanan',header_table)

# No barang NO PO   NO SJ customer  Tanggal SJ  Desk Barang Nama Pembeli    Kts Satuan  Harga satuan    Jml Valas   Mata uang   Biaya rata2

        row = 7
        worksheet.set_column(0, 0,19)
        worksheet.set_column(1, 1,13)
        worksheet.set_column(2, 2,4)
        worksheet.set_column(4, 4,19)
        worksheet.set_column(5, 5,13)
        worksheet.set_column(6, 6,4)
        worksheet.set_column(8, 8,19)
        worksheet.set_column(9, 9,13)
        worksheet.set_column(10, 10,4)
        worksheet.set_column(12, 12,19)
        worksheet.set_column(13, 13,13)
        worksheet.set_column(14, 14,4)
        worksheet.write(row,0, 'Source', header_table)
        worksheet.write(row,1, 'Barcode', header_table)
        worksheet.write(row,2, 'Qty', header_table)
        worksheet.write(row,4, 'Source', header_table)
        worksheet.write(row,5, 'Barcode', header_table)
        worksheet.write(row,6, 'Qty', header_table)
        worksheet.write(row,8, 'Source', header_table)
        worksheet.write(row,9, 'Barcode', header_table)
        worksheet.write(row,10, 'Qty', header_table)
        worksheet.write(row,12, 'Source', header_table)
        worksheet.write(row,13, 'Barcode', header_table)
        worksheet.write(row,14, 'Qty', header_table)
        # worksheet.write(row,3, 'Journal', header_table)
        # worksheet.write(row,4, 'Account', header_table)     
        # worksheet.write(row,5, 'Exp. Date', header_table)
        # worksheet.write(row,6, 'As of: %s'%(self.date.strftime("%d %b %Y")), header_table)
        # worksheet.write(row,7, '1-30', header_table)
        # worksheet.write(row,8, '31-60', header_table)
        # worksheet.write(row,9, '61-90', header_table)
        # worksheet.write(row,10, '91-120', header_table)
        # worksheet.write(row,11, 'Older', header_table)
        
        
        row = 8
        for rec in data_i:        
            worksheet.write(row, 0, (rec.get('source')),body_table)
            worksheet.write(row, 1, (rec.get('barcode')),body_table)
            worksheet.write(row, 2, (rec.get('qts')),body_table)
            row = row + 1
            # worksheet.write(row, 3, rec.get('journal') ,body_table)
            # worksheet.write(row, 4, (rec.get('account')),body_table)
            # worksheet.write(row, 5, (rec.get('exp_date') or rec.get('no_sj_wim')),body_table)
            # worksheet.write(row, 6, (rec.get('direction')),body_table)      
            # worksheet.write(row, 7, (rec.get('5') or '0'),body_right_table)
            # worksheet.write(row, 8, (rec.get('4')),body_table)
            # worksheet.write(row, 9, (rec.get('3')),body_table)  
            # worksheet.write(row, 10, (rec.get('2')),body_table) 
            # worksheet.write(row, 11, (rec.get('1')),body_table)

        row = 8        
        for rec in data_s:        
            worksheet.write(row, 12, (rec.get('name_s')),body_table)
            worksheet.write(row, 13, (rec.get('barcode_s')),body_table)
            worksheet.write(row, 14, (1),body_table)
            row = row + 1

        not_inv = []        
        for rec in data_s:
            if rec.get('barcode_s') not in [x['barcode']for x in data_i] or rec.get('name_s') not in [x['source']for x in data_i]:
                not_inv.append(rec)
        row = 8
        for rec in not_inv:        
            worksheet.write(row, 4, (rec.get('name_s')),body_table)
            worksheet.write(row, 5, (rec.get('barcode_s')),body_table)
            worksheet.write(row, 6, (1),body_table)
            row = row + 1

        not_scan = []        
        for rec in data_i:
            if rec.get('barcode') not in [x['barcode_s']for x in data_s] or rec.get('source') not in [x['name_s']for x in data_s]:
                not_scan.append(rec)

        row = 8
        for rec in not_scan:        
            worksheet.write(row, 8, (rec.get('source')),body_table)
            worksheet.write(row, 9, (rec.get('barcode')),body_table)
            worksheet.write(row, 10, (1),body_table)
            row = row + 1        
    
        workbook.close()
        out = base64.b64encode(fp.getvalue())
        fp.close()
        filename = ('Laporan Inventory Vs Scan Barcode.xlsx')
        return self.set_data_excel(out, filename)

    def set_data_excel(self, out, filename):
        """ Update data_file and name based from previous process output. And return action url for download excel. """
        self.write({'data_file': out, 'name': filename})

        return {
            'type':
            'ir.actions.act_url',
            'name':
            filename,
            'url':'/web/content?model=inv.vs.scan.report&field=data_file&filename_field=name&id=%s&download=true&filename=%s' % (self.id, filename,),
            'target': 'self'
        }

    def _get_line_i(self):
        query = """
        WITH qry AS(SELECT sp.id AS "id_sp",sp.name AS "source",spt.name AS "type_op",pp.barcode AS "barcode",sm.product_qty AS "qty" FROM stock_move sm
        LEFT JOIN stock_picking sp ON sp.id = sm.picking_id
        LEFT JOIN product_product pp ON pp.id = sm.product_id
        LEFT JOIN product_template pt ON pt.id = pp.product_tmpl_id
        LEFT JOIN stock_picking_type spt ON spt.id = sp.picking_type_id
        WHERE
        spt.code != 'mrp_operational'
        AND sp.state = 'done'
        AND sp.date_done::DATE BETWEEN %s AND %s
        AND sp.company_id = %s
        ORDER BY sp.name) SELECT * FROM qry
        """
        cr= self.env.cr
        cr.execute(query,(str(self.f_date),str(self.to_date),self.company_id.id))
        results= cr.dictfetchall()
        datax = []
        for x in results:
            x.update({'qts':1})
            for y in range(int(x['qty'])):
                datax.append(x)
        return datax

    def _get_line_s(self):
        query = """
        WITH qry AS(SELECT sp.name AS "name_s",pp.barcode AS "barcode_s" FROM wu_product_checked wpc
        LEFT JOIN stock_picking sp ON sp.id = wpc.do_number
        LEFT JOIN product_product pp ON pp.id = wpc.product
        LEFT JOIN product_template pt ON pt.id = pp.product_tmpl_id
        WHERE sp.date_done::DATE BETWEEN %s AND %s
        AND sp.company_id = %s) SELECT * FROM qry
        """
        cr= self.env.cr
        cr.execute(query,(str(self.f_date),str(self.to_date),self.company_id.id))
        results= cr.dictfetchall()
        return results