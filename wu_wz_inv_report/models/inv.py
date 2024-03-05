# -*- coding: utf-8 -*-

from odoo import api, fields, models, tools, _
import logging
_logger = logging.getLogger(__name__)
import base64
import datetime
import json
from datetime import date
from io import BytesIO
from calendar import monthrange
from odoo.exceptions import ValidationError
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter

class WizardCustomerInvReport(models.TransientModel):
    _name = 'wizard.inv'
    _description = 'Wizard Inv Report'

    start_date = fields.Date(string='Start Date', required=False)
    end_date = fields.Date(string='End Date', required=False)
    company_id = fields.Many2one('res.company',
                                 string='Company',
                                 required=False)
    name = fields.Char(string="Filename", readonly=True)
    data_file = fields.Binary(string="File", readonly=True)
    vendor_ids = fields.Many2many('res.partner', string="Customer")
    sales = fields.Many2many('res.users', string="Sales")
    product_ids = fields.Many2many('product.product',string='Products')
    product_msn = fields.Boolean(string='Produk Mesin',default=False)
    warehouse = fields.Selection([('Surabaya', 'Surabaya'),('Bali', 'Bali'),('Malang', 'Malang'),('Yogyakarta', 'Yogyakarta')],
        'Warehouse',default=False)
    group_by = fields.Selection([('product','Product'),('vendor','Vendor')],string='Group By', default='product')
    
    def button_print(self):
        data = self._get_data_purchase()
        if not data :
            raise ValidationError(_("Data Tidak ditemukan, Silahkan coba dengan Filter lainnya"))
        return self.generate_excel(data)

    def _get_data_purchase(self):
        domain = []
        vendor_filter = ""
        if self.vendor_ids:
            if len(self.vendor_ids) == 1:
                data_tuple = [self.vendor_ids.id]
            else:
                data_tuple = tuple(self.vendor_ids.ids)
            vendor_filter = data_tuple
            domain += [('partner_id','in',vendor_filter)]

        sales_filter = ""
        if self.sales:
            if len(self.sales) == 1:
                data_tuple = [self.sales.id]
            else:
                data_tuple = tuple(self.sales.ids)
            sales_filter = data_tuple
            domain += [('invoice_user_id','in',sales_filter)]
            # vendor_filter = ("AND po.partner_id IN %s") % (str(data_tuple))
        product_filter = ""
        if self.product_ids:
            if len(self.product_ids) == 1:
                product_tuple = "(%s)" % self.product_ids.id
            else:
                product_tuple = tuple(self.product_ids.ids)
            product_filter = (" AND po_line.product_id IN %s") % (str(product_tuple))
        domain += [('type', '=', 'out_invoice'),('state','=','posted'),('amount_residual_signed','>',0)]
        if self.start_date and self.end_date:
            domain += [('invoice_date_due','>=',self.start_date),('invoice_date_due','<=',self.end_date)]
        if self.company_id:
            domain+=[('company_id','=',self.company_id.id)]
        if self.warehouse:
            domain += [('warehouse_id.name','ilike',self.warehouse)]
        if self.product_msn:
            resline = self.env['account.move.line'].search([('product_id.nrs_product_mesin','=',True)])
            domain += [('invoice_line_ids','in',resline.ids)]
        res = self.env['account.move'].search(domain, order='invoice_partner_display_name,invoice_date_due asc')
        # mp = self.env['account.move']
        # where_query = mp._where_calc(domain)
        # tables, where_clause, where_params = where_query.get_sql()
        # select = """SELECT * FROM %s
        # WHERE %s"""
        # select = select % (tables, where_clause)
        # self.env.cr.execute(select, where_params)
        # results = self.env.cr.dictfetchall()
        # print("RESOOOOOOOOLLL", results)
        return res

    def generate_excel(self,data):
        # datas = []
        # n_date = False
        # for x in data:
        #     datas.append(('nama',x.partner_id.name))
        #     # datas.append(datetime.datetime.strptime(str(x.invoice_date_due), "%Y-%m-%d").date().strftime("%d-%m-%Y"))
        # # print("DATA", dict(datas))
        # n_date = datas
        # print("NDATE", n_date)
        # dictionary = {}
        # for key, val in n_date:
        #     dictionary.setdefault(key, val)
        # print(dictionary)
        """ Generate excel based from purchase.order record. """
        fp = BytesIO()
        workbook = xlsxwriter.Workbook(fp)
        worksheet = workbook.add_worksheet()
        
        # ========== Format ==============
        header_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'center'})
        header_table.set_font_size(12)
        header_table.set_font_name('Times New Roman')

        header_partner_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'left','text_wrap':True})
        header_partner_table.set_font_size(10)
        header_partner_table.set_font_name('Times New Roman')

        footer_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'left','num_format': 'Rp#,##0.00'})
        footer_table.set_font_size(10)
        footer_table.set_font_name('Times New Roman')

        date_fr = workbook.add_format({'num_format': 'dd/mm/yy'})
        date_fr.set_font_name('Times New Roman')
        date_fr.set_font_size(10)

        body_table = workbook.add_format()
        body_table.set_align('left')
        body_table.set_align('vcenter')
        body_table.set_font_size(10)
        body_table.set_font_name('Times New Roman')

        body_table_rp = workbook.add_format({'num_format': 'Rp#,##0.00'})
        body_table_rp.set_align('left')
        body_table_rp.set_align('vcenter')
        body_table_rp.set_font_size(10)
        body_table_rp.set_font_name('Times New Roman')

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
        worksheet.set_column(0, 6, 25)
        worksheet.set_column(1, 6, 25)
        worksheet.set_column(2, 6, 15)
        worksheet.set_column(3, 6, 15)
        worksheet.set_column(4, 6, 15)
        worksheet.set_column(5, 6, 15)
        worksheet.set_column(6, 6, 25)
        worksheet.set_column(7, 6, 15)
        # worksheet.set_column(8, 6, 15)
        # worksheet.merge_range('A2:L2',self.company_id.name,header_table)
        worksheet.merge_range('A3:I3','Report Faktur Belum Lunas',header_table)
        # worksheet.merge_range('A4:L4',(_('Dari %s s/d %s') % (self.start_date.strftime("%d %b %Y"),self.end_date.strftime("%d %b %Y"))),header_table)

# No barang NO PO   NO SJ Vendor    Tanggal SJ  Desk Barang Nama pemasok    Kts Satuan  Harga satuan    Jml Valas   Mata uang   Biaya rata2

        row = 6
        worksheet.write(row,0, 'Partner', header_table)
        worksheet.write(row,1, 'Number', header_table)
        worksheet.write(row,2, 'Invoice/Bill Date', header_table)
        worksheet.write(row,3, 'Due Date', header_table)
        # worksheet.write(row,3, 'Tgl. Pesan', header_table)
        worksheet.write(row,4, 'Total', header_table)
        worksheet.write(row,5, 'Amount Due', header_table)
        worksheet.write(row,6, 'Salesperson', header_table)
        worksheet.write(row,7, 'Company', header_table)
        # worksheet.write(row,7, 'Payment Date', header_table)
        # worksheet.write(row,8, 'Total Payment', header_table)
                
        # worksheet.write(row,7, 'Qty Diterima', header_table)
        # worksheet.write(row,8, 'Satuan', header_table)
        # worksheet.write(row,9, 'Harga Satuan', header_table)
        # worksheet.write(row,10, 'Diskon', header_table)
        # worksheet.write(row,11, 'Jml Valas', header_table)
        # worksheet.write(row,12, 'Mata Uang', header_table)
        # worksheet.write(row,13, 'rata-rata', header_table)
        
        row = 7
        nama_pemasok = ''
        no_inv = ''
        no_inv_barang = ''
        nama_partner_old = ''
        nama_partner = ''
        deskripsi = ''
        tgl_pesan = ''
        qty_pesan = ''
        total_all = 0.0
        price_all = 0.0
        avg_price_all = 0.0
        x_data = []
        for rec in data:
            
            if nama_partner != rec.partner_id.name:
                if len(nama_partner) > 1:
                    worksheet.write(row+2, 0, (rec.partner_id.name or '-'),body_table)
                    
                else:
                    worksheet.write(row, 0, (rec.partner_id.name or '-'),body_table)
                    
                nama_partner = rec.partner_id.name
                    
            if nama_pemasok != rec.partner_id.name:
                if len(nama_pemasok) > 1:

                    worksheet.write(('A%s')%(row+1), ('%s') % (nama_partner_old),footer_table)
                    worksheet.write(row, 4, total_all ,footer_table)
                    worksheet.write(row, 5, price_all ,footer_table)
                    # if total_all > 0.0:
                    #     avg_price_all = round((price_all/total_all), 2)
                    # worksheet.write(row, 13, avg_price_all ,header_right_table)
                    total_all = 0.0 
                    price_all = 0.0
                    avg_price_all = 0.0
                    # worksheet.write(row+2, 1, (rec.get('partner_name') or '-'),body_table)
                    
                    row = row + 2
                else:                                
                    worksheet.write(row, 1, (rec.partner_id.name),body_table)
                    
                
                nama_pemasok = rec.partner_id.name
                nama_partner_old = rec.partner_id.name
                # row = row + 1

            if no_inv != rec.name:
                codes = ''
                kode = ''
                worksheet.write(row, 1, (rec.name or '-'),body_table)

                # codes = rec.get('deskripsi')
                # kode = codes.replace('[','').replace(']',',').split(',')[0]
                # worksheet.write(row, 5, (kode or '-'),body_table)
                # worksheet.write(row, 6, (rec.get('deskripsi') or '-'),body_table)
                no_inv = rec.name
                # row = row + 1
            

            # worksheet.write(row, 0, (rec.partner_id.name or '-'),body_table)
            worksheet.write(row, 2, rec.invoice_date,date_fr)
            worksheet.write(row, 3, rec.invoice_date_due,date_fr)
            worksheet.write(row, 4, rec.amount_total_signed,body_table_rp)
            worksheet.write(row, 5, rec.amount_residual_signed,body_table_rp)
            worksheet.write(row, 6, rec.invoice_user_id.name,body_table)
            worksheet.write(row, 7, rec.company_id.name,body_table)

            # matikan loop payment date
            # x_data = []
            # if 'title' in rec.invoice_payments_widget:
            #     n_data = json.loads(rec.invoice_payments_widget).get('content')
            #     for y in n_data:
            #         worksheet.write(row, 7, (datetime.datetime.strptime(str(y['date']), "%Y-%m-%d").date()).strftime("%d-%m-%Y"),body_table)
            #         worksheet.write(row, 8, y['amount'],body_table_rp)
            #         row = row+1
            #     row = row-1
            #         x_data.append(y['date'])
            # print("DATATATAT", x_data)
            # for z in x_data:
            #     print("M_DATA", z)
            #     worksheet.write(row, 7, z,body_right_table)
                # row = row+1
            total_all += rec.amount_total_signed
            # total_price = (rec.get('qty_terima') * rec.get('price_unit')) - rec.get('diskon')
            price_all += rec.amount_residual_signed
            # avg_price = round((total_price/ rec.get('qty_terima')), 2)
            # worksheet.write(row, 8, (rec.get('satuan') or '0'),body_right_table)
            # worksheet.write(row, 9, (rec.get('price_unit') or '0'),body_right_table)
            # worksheet.write(row, 10, (rec.get('diskon') or '0'),body_right_table)
            # worksheet.write(row, 11, (total_price or '0'),body_right_table)
            # worksheet.write(row, 12, (rec.get('mata_uang') or '0'),body_right_table)
            # worksheet.write(row, 13, (avg_price or '0'),body_right_table)
            


            row = row + 1
        
        worksheet.write(('A%s')%(row+1), ('%s') % (nama_partner),footer_table)
        worksheet.write(row,4, total_all ,footer_table)
        worksheet.write(row, 5, price_all ,footer_table)
        worksheet.write(row+1, 3, 'Total' ,footer_table)
        worksheet.write(row+1, 4, sum([x.amount_total_signed for x in data]) ,footer_table)
        worksheet.write(row+1, 5, sum([x.amount_residual_signed for x in data]) ,footer_table)
        # if total_all > 0.0:
        #     avg_price_all = round((price_all/total_all), 2)
        # worksheet.write(row, 13, avg_price_all ,header_right_table)
        workbook.close()
        out = base64.b64encode(fp.getvalue())
        fp.close()
        filename = ('Report Faktur Belum Lunas %s'+'%s'+'%s.xlsx') % (
            self.company_id.name if self.company_id.name else '',
            self.start_date if self.start_date else '',
            self.end_date if self.end_date else '')
        return self.set_data_excel(out, filename)

    def set_data_excel(self, out, filename):
        """ Update data_file and name based from previous process output. And return action url for download excel. """
        self.write({'data_file': out, 'name': filename})

        return {
            'type':
            'ir.actions.act_url',
            'name':
            filename,
            'url':'/web/content?model=wizard.inv&field=data_file&filename_field=name&id=%s&download=true&filename=%s' % (self.id, filename,),
            # 'url':
            # '/web/content/%s/%s/data_file/%s' % (
            #     self._name,
            #     self.id,
            #     filename,
            # ),
            'target': 'self'
        }

class WizardVbillReport(models.TransientModel):
    _name = 'wizard.vbill'
    _description = 'Wizard Vbill Report'

    start_date = fields.Date(string='Start Date', required=False)
    end_date = fields.Date(string='End Date', required=False)
    company_id = fields.Many2one('res.company',
                                 string='Company',
                                 required=False)
    name = fields.Char(string="Filename", readonly=True)
    data_file = fields.Binary(string="File", readonly=True)
    vendor_ids = fields.Many2many('res.partner', string="Vendor")
    product_ids = fields.Many2many('product.product',string='Products')
    group_by = fields.Selection([('product','Product'),('vendor','Vendor')],string='Group By', default='product')
    
    def button_print(self):
        print("JALAN VBILL")
        data = self._get_data_vbill()
        if not data :
            raise ValidationError(_("Data Tidak ditemukan, Silahkan coba dengan Filter lainnya"))
        return self.generate_excel(data)

    def _get_data_vbill(self):
        domain = []
        vendor_filter = ""
        if self.vendor_ids:
            if len(self.vendor_ids) == 1:
                data_tuple = [self.vendor_ids.id]
            else:
                data_tuple = tuple(self.vendor_ids.ids)
            vendor_filter = data_tuple
            domain += [('partner_id','in',vendor_filter)]
            # vendor_filter = ("AND po.partner_id IN %s") % (str(data_tuple))
        product_filter = ""
        if self.product_ids:
            if len(self.product_ids) == 1:
                product_tuple = "(%s)" % self.product_ids.id
            else:
                product_tuple = tuple(self.product_ids.ids)
            product_filter = (" AND po_line.product_id IN %s") % (str(product_tuple))
        domain += [
        ('type', '=', 'in_invoice'),
        ('state','=','posted'),
        ('amount_residual_signed','>',0)
        # ,('amount_residual_signed','>',0)
        ]
        if self.start_date and self.end_date:
            domain += [('invoice_date_due','>=',self.start_date),('invoice_date_due','<=',self.end_date)]
        if self.company_id:
            domain+=[('company_id','=',self.company_id.id)]
        res = self.env['account.move'].search(domain, order='invoice_partner_display_name,invoice_date_due asc')
        # mp = self.env['account.move']
        # where_query = mp._where_calc(domain)
        # tables, where_clause, where_params = where_query.get_sql()
        # select = """SELECT * FROM %s
        # WHERE %s"""
        # select = select % (tables, where_clause)
        # self.env.cr.execute(select, where_params)
        # results = self.env.cr.dictfetchall()
        # print("RESOOOOOOOOLLL", results)
        return res

    def generate_excel(self,data):
        # datas = []
        # n_date = False
        # for x in data:
        #     datas.append(('nama',x.partner_id.name))
        #     # datas.append(datetime.datetime.strptime(str(x.invoice_date_due), "%Y-%m-%d").date().strftime("%d-%m-%Y"))
        # # print("DATA", dict(datas))
        # n_date = datas
        # print("NDATE", n_date)
        # dictionary = {}
        # for key, val in n_date:
        #     dictionary.setdefault(key, val)
        # print(dictionary)
        """ Generate excel based from purchase.order record. """
        fp = BytesIO()
        workbook = xlsxwriter.Workbook(fp)
        worksheet = workbook.add_worksheet()
        
        # ========== Format ==============
        header_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'center'})
        header_table.set_font_size(12)
        header_table.set_font_name('Times New Roman')

        header_partner_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'left','text_wrap':True})
        header_partner_table.set_font_size(10)
        header_partner_table.set_font_name('Times New Roman')

        footer_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'left','num_format': 'Rp#,##0.00'})
        footer_table.set_font_size(10)
        footer_table.set_font_name('Times New Roman')

        date_fr = workbook.add_format({'num_format': 'dd/mm/yy'})
        date_fr.set_font_name('Times New Roman')
        date_fr.set_font_size(10)

        body_table = workbook.add_format()
        body_table.set_align('left')
        body_table.set_align('vcenter')
        body_table.set_font_size(10)
        body_table.set_font_name('Times New Roman')

        body_table_rp = workbook.add_format({'num_format': 'Rp#,##0.00'})
        body_table_rp.set_align('left')
        body_table_rp.set_align('vcenter')
        body_table_rp.set_font_size(10)
        body_table_rp.set_font_name('Times New Roman')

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
        worksheet.set_column(0, 6, 25)
        worksheet.set_column(1, 6, 25)
        worksheet.set_column(2, 6, 15)
        worksheet.set_column(3, 6, 15)
        worksheet.set_column(4, 6, 15)
        worksheet.set_column(5, 6, 15)
        worksheet.set_column(6, 6, 25)
        worksheet.set_column(7, 6, 15)
        worksheet.set_column(8, 6, 15)
        worksheet.set_column(9, 6, 15)
        worksheet.set_column(10, 6, 15)
        # worksheet.merge_range('A2:L2',self.company_id.name,header_table)
        worksheet.merge_range('A3:I3','Laporan Vendor Bill',header_table)
        # worksheet.merge_range('A4:L4',(_('Dari %s s/d %s') % (self.start_date.strftime("%d %b %Y"),self.end_date.strftime("%d %b %Y"))),header_table)

# No barang NO PO   NO SJ Vendor    Tanggal SJ  Desk Barang Nama pemasok    Kts Satuan  Harga satuan    Jml Valas   Mata uang   Biaya rata2

        row = 6
        worksheet.write(row,0, 'Partner', header_table)
        worksheet.write(row,1, 'Reference', header_table)
        worksheet.write(row,2, 'Number', header_table)
        worksheet.write(row,3, 'Invoice/Bill Date', header_table)
        worksheet.write(row,4, 'Amount Due', header_table)
        worksheet.write(row,5, 'Payment Terms', header_table)
        worksheet.write(row,6, 'Due Date', header_table)
        # worksheet.write(row,3, 'Tgl. Pesan', header_table)
        worksheet.write(row,7, 'Total', header_table)
        worksheet.write(row,8, 'Payment Date', header_table)
        worksheet.write(row,9, 'Total Payment', header_table)
                
        # worksheet.write(row,7, 'Qty Diterima', header_table)
        # worksheet.write(row,8, 'Satuan', header_table)
        # worksheet.write(row,9, 'Harga Satuan', header_table)
        # worksheet.write(row,10, 'Diskon', header_table)
        # worksheet.write(row,11, 'Jml Valas', header_table)
        # worksheet.write(row,12, 'Mata Uang', header_table)
        # worksheet.write(row,13, 'rata-rata', header_table)
        
        row = 7
        nama_pemasok = ''
        no_inv = ''
        no_inv_barang = ''
        nama_partner_old = ''
        nama_partner = ''
        deskripsi = ''
        tgl_pesan = ''
        qty_pesan = ''
        total_all = 0.0
        price_all = 0.0
        avg_price_all = 0.0
        x_data = []
        no_ref =''
        for rec in data:
            
            if nama_partner != rec.partner_id.name:
                if len(nama_partner) > 1:
                    worksheet.write(row+2, 0, (rec.partner_id.name or '-'),body_table)
                    
                else:
                    worksheet.write(row, 0, (rec.partner_id.name or '-'),body_table)
                    
                nama_partner = rec.partner_id.name
                    
            if nama_pemasok != rec.partner_id.name:
                if len(nama_pemasok) > 1:

                    worksheet.write(('A%s')%(row+1), ('%s') % (nama_partner_old),footer_table)
                    worksheet.write(row, 7, total_all ,footer_table)
                    worksheet.write(row, 4, price_all ,footer_table)
                    # if total_all > 0.0:
                    #     avg_price_all = round((price_all/total_all), 2)
                    # worksheet.write(row, 13, avg_price_all ,header_right_table)
                    total_all = 0.0 
                    price_all = 0.0
                    avg_price_all = 0.0
                    # worksheet.write(row+2, 1, (rec.get('partner_name') or '-'),body_table)
                    
                    row = row + 2
                # else:                                
                #     worksheet.write(row, 12, (rec.partner_id.name),body_table)
                    
                
                nama_pemasok = rec.partner_id.name
                nama_partner_old = rec.partner_id.name
                # row = row + 1

            if no_inv != rec.name:
                codes = ''
                kode = ''
                worksheet.write(row, 2, (rec.name or '-'),body_table)
                no_inv = rec.name

            if no_ref != rec.ref:
                codes = ''
                kode = ''
                worksheet.write(row, 1, (rec.ref or '-'),body_table)
                no_ref = rec.ref
            

            # worksheet.write(row, 0, (rec.partner_id.name or '-'),body_table)
            worksheet.write(row, 3, rec.invoice_date,date_fr)
            worksheet.write(row, 4, rec.amount_residual_signed,body_table_rp)
            worksheet.write(row, 5, rec.invoice_payment_term_id.name or '-',body_table)
            worksheet.write(row, 6, rec.invoice_date_due,date_fr)
            worksheet.write(row, 7, rec.amount_total_signed,body_table_rp)
            x_data = []
            if 'title' in rec.invoice_payments_widget:
                n_data = json.loads(rec.invoice_payments_widget).get('content')
                for y in n_data:
                    worksheet.write(row, 8, (datetime.datetime.strptime(str(y['date']), "%Y-%m-%d").date()).strftime("%d-%m-%Y"),body_table)
                    worksheet.write(row, 9, y['amount'],body_table_rp)
                    row = row+1
                row = row-1
            #         x_data.append(y['date'])
            # print("DATATATAT", x_data)
            # for z in x_data:
            #     print("M_DATA", z)
            #     worksheet.write(row, 7, z,body_right_table)
                # row = row+1
            total_all += rec.amount_total_signed
            # total_price = (rec.get('qty_terima') * rec.get('price_unit')) - rec.get('diskon')
            price_all += rec.amount_residual_signed
            # avg_price = round((total_price/ rec.get('qty_terima')), 2)
            # worksheet.write(row, 8, (rec.get('satuan') or '0'),body_right_table)
            # worksheet.write(row, 9, (rec.get('price_unit') or '0'),body_right_table)
            # worksheet.write(row, 10, (rec.get('diskon') or '0'),body_right_table)
            # worksheet.write(row, 11, (total_price or '0'),body_right_table)
            # worksheet.write(row, 12, (rec.get('mata_uang') or '0'),body_right_table)
            # worksheet.write(row, 13, (avg_price or '0'),body_right_table)
            


            row = row + 1
        
        worksheet.write(('A%s')%(row+1), ('%s') % (nama_partner),footer_table)
        worksheet.write(row,7, total_all ,footer_table)
        worksheet.write(row, 4, price_all ,footer_table)
        worksheet.write(row+1, 3, "Total" ,footer_table)
        worksheet.write(row+1, 7, sum([x.amount_total_signed for x in data]) ,footer_table)
        worksheet.write(row+1, 4, sum([x.amount_residual_signed for x in data]) ,footer_table)
        # if total_all > 0.0:
        #     avg_price_all = round((price_all/total_all), 2)
        # worksheet.write(row, 13, avg_price_all ,header_right_table)
        workbook.close()
        out = base64.b64encode(fp.getvalue())
        fp.close()
        filename = ('Laporan Vendor Bill %s'+'%s'+'%s.xlsx') % (
            self.company_id.name if self.company_id.name else '',
            self.start_date if self.start_date else '',
            self.end_date if self.end_date else '')
        return self.set_data_excel(out, filename)

    def set_data_excel(self, out, filename):
        """ Update data_file and name based from previous process output. And return action url for download excel. """
        self.write({'data_file': out, 'name': filename})

        return {
            'type':
            'ir.actions.act_url',
            'name':
            filename,
            'url':'/web/content?model=wizard.vbill&field=data_file&filename_field=name&id=%s&download=true&filename=%s' % (self.id, filename,),
            # 'url':
            # '/web/content/%s/%s/data_file/%s' % (
            #     self._name,
            #     self.id,
            #     filename,
            # ),
            'target': 'self'
        }