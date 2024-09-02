from odoo import api, fields, models, tools, _
import logging
_logger = logging.getLogger(__name__)
import base64
import socket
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

class WizardReportOmset(models.TransientModel):
    _name = 'omset.report'
    _description = 'Report Omset'

    f_date = fields.Datetime(string='From', required=True ,default=fields.Date.today())
    to_date = fields.Datetime(string='To', required=True,default=fields.Date.today())
    data_file = fields.Binary(string="File", readonly=True)
    name = fields.Char(string="Filename", readonly=True)
    warehouse = fields.Char()
    company_ids = fields.Many2many('res.company',required=True)
    # data = fields.Float(string="Data count :",readonly=True)
    
    def button_print(self):
        data_o = self._get_data_omset_company()
        data_s = self._get_data_omset_company_per_sales()
        data_d = self._get_data_omset_company_per_department()
        data_call =self._get_data_omset_company_all()
        if not data_o:
            raise ValidationError(_("Data Tidak ditemukan, Silahkan coba dengan Filter lainnya"))
        return self.generate_excel(data_o,data_s,data_d,data_call)

    def _get_data_omset_company(self):
        company_filter = ""
        if self.company_ids:
            if len(self.company_ids) == 1:
                data_tuple = "(%s)" % self.company_ids.id
            else:
                data_tuple = tuple(self.company_ids.ids)
            company_filter = ("AND so.company_id IN %s") % (str(data_tuple))
        res = self._get_line_omset_company(company_filter)
        return res

    def _get_data_omset_company_per_sales(self):
        company_filter = ""
        if self.company_ids:
            if len(self.company_ids) == 1:
                data_tuple = "(%s)" % self.company_ids.id
            else:
                data_tuple = tuple(self.company_ids.ids)
            company_filter = ("AND so.company_id IN %s") % (str(data_tuple))
        res = self._get_line_omset_company_per_sales(company_filter)
        return res

    def _get_data_omset_company_per_department(self):
        company_filter = ""
        if self.company_ids:
            if len(self.company_ids) == 1:
                data_tuple = "(%s)" % self.company_ids.id
            else:
                data_tuple = tuple(self.company_ids.ids)
            company_filter = ("AND so.company_id IN %s") % (str(data_tuple))
        res = self._get_line_omset_company_per_department(company_filter)
        return res

    def _get_data_omset_company_all(self):
        company_filter = ""
        if self.company_ids:
            if len(self.company_ids) == 1:
                data_tuple = "(%s)" % self.company_ids.id
            else:
                data_tuple = tuple(self.company_ids.ids)
            company_filter = ("AND so.company_id IN %s") % (str(data_tuple))
        res = self._get_line_omset_company_all(company_filter)
        return res

    def generate_excel(self,data_o,data_s,data_d,data_call):
        fp = BytesIO()
        workbook = xlsxwriter.Workbook(fp)
        worksheet = workbook.add_worksheet('Omzet %s'%(str(self.to_date.strftime('%B %Y'))))
        
        # ========== Format ==============
        header_table_0 = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True,'font_name':'Arial'})
        header_table_0.set_font_size(12)
        header_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True,'border':1,'font_name':'Arial'})
        header_table.set_bg_color('#c5ddfa')
        header_table.set_font_size(12)

        tot_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'left','text_wrap':True,'border':1,'font_name':'Arial'})
        tot_table.set_bg_color('#c5ddfa')
        tot_table.set_font_size(12)
        tot_table.set_num_format('Rp #,##0.00')

        tot_table1 = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True,'border':1,'font_name':'Arial'})
        tot_table1.set_bg_color('#c5ddfa')
        tot_table1.set_font_size(12)
        tot_table1.set_num_format('Rp #,##0.00')

        tot_table_o = workbook.add_format({'valign':'vcenter','align':'left','text_wrap':True,'border':1,'font_name':'Arial'})
        tot_table_o.set_bg_color('#c5ddfa')
        tot_table_o.set_font_size(12)
        tot_table_o.set_num_format('Rp #,##0.00')

        header_partner_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'left','text_wrap':True})
        header_partner_table.set_font_size(12)
        header_partner_table.set_font_name('Arial')

        body_table = workbook.add_format()
        body_table.set_align('left')
        body_table.set_align('vcenter')
        body_table.set_font_size(12)
        body_table.set_font_name('Arial')
        body_table.set_num_format('Rp #,##0.00')

        body_right_table = workbook.add_format()
        body_right_table.set_align('right')
        body_right_table.set_align('vcenter')
        body_right_table.set_font_size(12)
        body_right_table.set_font_name('Arial')
        body_right_table.set_num_format('#,##0.00')

        header_right_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True})
        header_right_table.set_align('right')
        header_right_table.set_align('vcenter')
        header_right_table.set_font_size(12)
        header_right_table.set_font_name('Arial')
        header_right_table.set_num_format('#,##0.00')

        # ========== Header ==============
        worksheet.set_column(1, 8,26)
        worksheet.set_default_row(18)
        worksheet.merge_range('B1:H2',"OMZET CV. WUJUD UNGGUL ( %s )\n %s."%(self.warehouse,self.to_date.strftime('%B %Y')),header_table_0)

# No barang NO PO   NO SJ customer  Tanggal SJ  Desk Barang Nama Pembeli    Kts Satuan  Harga satuan    Jml Valas   Mata uang   Biaya rata2

        row = 3
        worksheet.write(row,1, 'Company', header_table)
        worksheet.write(row,2, 'Week 1', header_table)
        worksheet.write(row,3, 'Week 2', header_table)
        worksheet.write(row,4, 'Week 3', header_table)
        worksheet.write(row,5, 'Week 4', header_table)
        worksheet.write(row,6, 'Week 5', header_table)
        worksheet.write(row,7, '', header_table)
        row = 4
        tot_comp = 2 if len(self.company_ids)>1 else 1
        wu_data = []
        su_data = []
        for y in data_o:
            if y['name'] =='Wujud Unggul':
                wu_data.append(y)
            if y['name'] == 'Subagio':
                su_data.append(y)
        if tot_comp == 1:
            if wu_data:
                i = 0
                for rec in wu_data:
                    worksheet.write(row, 1, (rec.get('name')),body_table)
                    worksheet.write(row, 2+i, (rec.get('sum')),body_table)
                    worksheet.write(row, 7, ('=SUM(C5:G5)'),body_table)
                    i=i+1
            if su_data:
                i = 0
                for rec in su_data:
                    worksheet.write(row, 1, (rec.get('name')),body_table)
                    worksheet.write(row, 2+i, (rec.get('sum')),body_table)
                    worksheet.write(row, 7, ('=SUM(C5:G5)'),body_table)
                    i=i+1
        if tot_comp == 2:
            i = 0
            for rec in wu_data:
                worksheet.write(row, 1, (rec.get('name')),body_table)
                worksheet.write(row, 2+i, (rec.get('sum')),body_table)
                worksheet.write(row, 7, ('=SUM(C5:G5)'),body_table)
                i=i+1
            i = 0
            for rec in su_data:
                worksheet.write(row+1, 1, (rec.get('name')),body_table)
                worksheet.write(row+1, 2+i, (rec.get('sum')),body_table)
                worksheet.write(row+1, 7, ('=SUM(C6:G6)'),body_table)
                i=i+1
        # for x in data_o:

        worksheet.write(row+tot_comp,1, 'Total', tot_table)
        if tot_comp == 2:
            worksheet.write(row+tot_comp,2, '=SUM(C5:C6)', tot_table)
            worksheet.write(row+tot_comp,3, '=SUM(D5:D6)', tot_table)
            worksheet.write(row+tot_comp,4, '=SUM(E5:E6)', tot_table)
            worksheet.write(row+tot_comp,5, '=SUM(F5:F6)', tot_table)
            worksheet.write(row+tot_comp,6, '=SUM(G5:G6)', tot_table)
            worksheet.write(row+tot_comp,7, '=SUM(C7:G7)', tot_table)
            row = row+tot_comp
        if tot_comp == 1:
            worksheet.write(row+tot_comp,2, '=SUM(C5)', tot_table)
            worksheet.write(row+tot_comp,3, '=SUM(D5)', tot_table)
            worksheet.write(row+tot_comp,4, '=SUM(E5)', tot_table)
            worksheet.write(row+tot_comp,5, '=SUM(F5)', tot_table)
            worksheet.write(row+tot_comp,6, '=SUM(G5)', tot_table)
            worksheet.write(row+tot_comp,7, '=SUM(C6:G6)', tot_table)
            row = row+tot_comp

        rows = row+3
        worksheet.write(rows,1, 'Salesperson', header_table)
        worksheet.write(rows,2, 'Week 1', header_table)
        worksheet.write(rows,3, 'Week 2', header_table)
        worksheet.write(rows,4, 'Week 3', header_table)
        worksheet.write(rows,5, 'Week 4', header_table)
        worksheet.write(rows,6, 'Week 5', header_table)
        worksheet.write(rows,7, '', header_table)

        rows = rows+1
        sale_name = []
        not_dbl = []
        week_dp = []
        week = []
        f_row = []
        for x in data_s:
            sale_name.append(x['login'])
            week_dp.append(x['weekly'])
        [not_dbl.append(x) for x in sale_name if x not in not_dbl]
        [week.append(x) for x in week_dp if x not in week]
        week = sorted(week)
        for rec in not_dbl:
            worksheet.write(rows, 1, (rec),tot_table_o)
            i = 0
            for c in range(len([x for x in week ])):
                worksheet.write(rows, 2+i, (sum([z['sum'] for z in data_s if z['login'] == rec and z['weekly'] == week[i]])),body_table)
                worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                f_row.append(rows)
                i=i+1
            # for z in data_s:
            #     if z['login'] == rec:
            #         worksheet.write(rows, 2+i, (z['sum']),body_table)
            #         worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
            #         i=i+1
            rows = rows+1
        worksheet.write(rows,1, 'Total', tot_table)
        if tot_comp == 2:
            worksheet.write(rows,2, '=SUM(C%s:C%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,3, '=SUM(D%s:D%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,4, '=SUM(E%s:E%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,5, '=SUM(F%s:F%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,6, '=SUM(G%s:G%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,7, '=SUM(H%s:H%s)'%(f_row[0]+1,rows), tot_table)
        if tot_comp == 1:
            worksheet.write(rows,2, '=SUM(C%s:C%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,3, '=SUM(D%s:D%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,4, '=SUM(E%s:E%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,5, '=SUM(F%s:F%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,6, '=SUM(G%s:G%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,7, '=SUM(H%s:H%s)'%(f_row[0]+1,rows), tot_table)

        rows = rows+2
        worksheet.write(rows,1, 'Departement', header_table)
        worksheet.write(rows,2, 'Week 1', header_table)
        worksheet.write(rows,3, 'Week 2', header_table)
        worksheet.write(rows,4, 'Week 3', header_table)
        worksheet.write(rows,5, 'Week 4', header_table)
        worksheet.write(rows,6, 'Week 5', header_table)
        worksheet.write(rows,7, '', header_table)
        rows = rows+1

        if tot_comp == 2:
            worksheet.merge_range('B%s:H%s'%(rows+1,rows+1),"Wujud Unggul",tot_table1)

            rows = rows+1
            dprt_name = []
            not_dbw = []
            week_dp = []
            week = []
            f_row = []
            for x in data_d:
                if x['name'] == 'Wujud Unggul':
                    dprt_name.append(x['department'])
                    week_dp.append(x['weekly'])
            [not_dbw.append(x) for x in dprt_name if x not in not_dbw]
            [week.append(x) for x in week_dp if x not in week]
            week = sorted(week)
            for rec in not_dbw:
                worksheet.write(rows, 1, (rec),tot_table_o)
                i = 0
                for c in range(len([x for x in week ])):
                    worksheet.write(rows, 2+i, (sum([z['sum'] for z in data_d if z['department'] == rec and z['name'] == 'Wujud Unggul' and z['weekly'] == week[i]])),body_table)
                    worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                    f_row.append(rows)
                    i=i+1
                # for z in data_d:
                #     if z['department'] == rec and z['name'] == 'Wujud Unggul':
                #         worksheet.write(rows, 2+i, (z['sum']),body_table)
                #         worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                #         i=i+1
                rows = rows+1

            worksheet.merge_range('B%s:H%s'%(rows+1,rows+1),"Subagio",tot_table1)

            rows = rows+1
            dprt_name = []
            not_dbs = []
            week_dp = []
            week = []
            for x in data_d:
                if x['name'] == 'Subagio':
                    dprt_name.append(x['department'])
                    week_dp.append(x['weekly'])
            [not_dbs.append(x) for x in dprt_name if x not in not_dbs]
            [week.append(x) for x in week_dp if x not in week]
            week = sorted(week)
            for rec in not_dbs:
                worksheet.write(rows, 1, (rec),tot_table_o)
                i = 0
                for c in range(len([x for x in week ])):
                    worksheet.write(rows, 2+i, (sum([z['sum'] for z in data_d if z['department'] == rec and z['name'] == 'Subagio' and z['weekly'] == week[i]])),body_table)
                    worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                    i=i+1
                # for z in data_d:
                #     if z['department'] == rec and z['name'] == 'Subagio':
                #         worksheet.write(rows, 2+i, (z['sum']),body_table)
                #         worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                #         i=i+1
                rows = rows+1
            worksheet.write(rows,1, 'Total', tot_table)
            worksheet.write(rows,2, '=SUM(C%s:C%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,3, '=SUM(D%s:D%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,4, '=SUM(E%s:E%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,5, '=SUM(F%s:F%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,6, '=SUM(G%s:G%s)'%(f_row[0]+1,rows), tot_table)
            worksheet.write(rows,7, '=SUM(H%s:H%s)'%(f_row[0]+1,rows), tot_table)

        if tot_comp == 1:
            worksheet.merge_range('B%s:H%s'%(rows+1,rows+1),str(self.company_ids.name),tot_table1)

            if self.company_ids.id == 1: 
                rows = rows+1
                dprt_name = []
                not_dbw = []
                week_dp = []
                week = []
                f_row = []
                for x in data_d:
                    if x['name'] == 'Wujud Unggul':
                        dprt_name.append(x['department'])
                        week_dp.append(x['weekly'])
                [not_dbw.append(x) for x in dprt_name if x not in not_dbw]
                [week.append(x) for x in week_dp if x not in week]
                for rec in not_dbw:
                    worksheet.write(rows, 1, (rec),tot_table_o)
                    i = 0
                    for c in range(len([x for x in week ])):
                        worksheet.write(rows, 2+i, (sum([z['sum'] for z in data_d if z['department'] == rec and z['name'] == 'Wujud Unggul' and z['weekly'] == week[i]])),body_table)
                        worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                        f_row.append(rows)
                        i=i+1
                    # for z in data_d:
                    #     if z['department'] == rec and z['name'] == 'Wujud Unggul':
                    #         worksheet.write(rows, 2+i, (z['sum'] if z['weekly'] == week[i] else 0),body_table)
                    #         worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                    #         i=i+1
                    rows = rows+1
                worksheet.write(rows,1, 'Total', tot_table)
                worksheet.write(rows,2, '=SUM(C%s:C%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,3, '=SUM(D%s:D%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,4, '=SUM(E%s:E%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,5, '=SUM(F%s:F%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,6, '=SUM(G%s:G%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,7, '=SUM(H%s:H%s)'%(f_row[0]+1,rows), tot_table)

            if self.company_ids.id == 2: 
                rows = rows+1
                dprt_name = []
                not_dbw = []
                week_dp = []
                week = []
                f_row = []
                for x in data_d:
                    if x['name'] == 'Subagio':
                        dprt_name.append(x['department'])
                        week_dp.append(x['weekly'])
                [not_dbw.append(x) for x in dprt_name if x not in not_dbw]
                [week.append(x) for x in week_dp if x not in week]
                for rec in not_dbw:
                    worksheet.write(rows, 1, (rec),tot_table_o)
                    i = 0
                    for c in range(len([x for x in week ])):
                        worksheet.write(rows, 2+i, (sum([z['sum'] for z in data_d if z['department'] == rec and z['name'] == 'Subagio' and z['weekly'] == week[i]])),body_table)
                        worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                        f_row.append(rows)
                        i=i+1
                    # for z in data_d:
                    #     if z['department'] == rec and z['name'] == 'Wujud Unggul':
                    #         worksheet.write(rows, 2+i, (z['sum'] if z['weekly'] == week[i] else 0),body_table)
                    #         worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                    #         i=i+1
                    rows = rows+1
                worksheet.write(rows,1, 'Total', tot_table)
                worksheet.write(rows,2, '=SUM(C%s:C%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,3, '=SUM(D%s:D%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,4, '=SUM(E%s:E%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,5, '=SUM(F%s:F%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,6, '=SUM(G%s:G%s)'%(f_row[0]+1,rows), tot_table)
                worksheet.write(rows,7, '=SUM(H%s:H%s)'%(f_row[0]+1,rows), tot_table)

        # ==========================================================================

        rows = rows+3
        worksheet.merge_range('B%s:H%s'%(rows,rows+1),"OMZET CV. WUJUD UNGGUL\n %s."%(self.to_date.strftime('%B %Y')),header_table_0)

        rows = rows+1
        worksheet.write(rows,1, 'Company', header_table)
        worksheet.write(rows,2, 'Week 1', header_table)
        worksheet.write(rows,3, 'Week 2', header_table)
        worksheet.write(rows,4, 'Week 3', header_table)
        worksheet.write(rows,5, 'Week 4', header_table)
        worksheet.write(rows,6, 'Week 5', header_table)
        worksheet.write(rows,7, '', header_table)
        rows = rows+1
        tot_comp = 2 if len(self.company_ids)>1 else 1
        wu_data = []
        su_data = []
        f_row = []
        for y in data_call:
            if y['name'] =='Wujud Unggul':
                wu_data.append(y)
            if y['name'] == 'Subagio':
                su_data.append(y)
        if tot_comp == 1:
            if wu_data:
                i = 0
                for rec in wu_data:
                    worksheet.write(rows, 1, (rec.get('name')),body_table)
                    worksheet.write(rows, 2+i, (rec.get('sum')),body_table)
                    worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                    f_row.append(rows)
                    i=i+1
            if su_data:
                i = 0
                for rec in su_data:
                    worksheet.write(rows, 1, (rec.get('name')),body_table)
                    worksheet.write(rows, 2+i, (rec.get('sum')),body_table)
                    worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                    f_row.append(rows)
                    i=i+1
        if tot_comp == 2:
            i = 0
            for rec in wu_data:
                worksheet.write(rows, 1, (rec.get('name')),body_table)
                worksheet.write(rows, 2+i, (rec.get('sum')),body_table)
                worksheet.write(rows, 7, ('=SUM(C%s:G%s)'%(rows+1,rows+1)),body_table)
                f_row.append(rows)
                i=i+1
            i = 0
            for rec in su_data:
                worksheet.write(rows+1, 1, (rec.get('name')),body_table)
                worksheet.write(rows+1, 2+i, (rec.get('sum')),body_table)
                worksheet.write(rows+1, 7, ('=SUM(C%s:G%s)'%(rows+2,rows+2)),body_table)
                i=i+1
        # for x in data_o:

        worksheet.write(rows+tot_comp,1, 'Total', tot_table)
        if tot_comp == 2:
            worksheet.write(rows+tot_comp,2, '=SUM(C%s:C%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,3, '=SUM(D%s:D%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,4, '=SUM(E%s:E%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,5, '=SUM(F%s:F%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,6, '=SUM(G%s:G%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,7, '=SUM(H%s:H%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            rows = rows+tot_comp
        if tot_comp == 1:
            worksheet.write(rows+tot_comp,2, '=SUM(C%s:C%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,3, '=SUM(D%s:D%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,4, '=SUM(E%s:E%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,5, '=SUM(F%s:F%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,6, '=SUM(G%s:G%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            worksheet.write(rows+tot_comp,7, '=SUM(H%s:H%s)'%(f_row[0]+1,rows+tot_comp), tot_table)
            rows = rows+tot_comp


    
        workbook.close()
        out = base64.b64encode(fp.getvalue())
        fp.close()
        filename = ('Report Omset.xlsx')
        return self.set_data_excel(out, filename)

    def set_data_excel(self, out, filename):
        self.write({'data_file': out, 'name': filename})

        return {
            'type':
            'ir.actions.act_url',
            'name':
            filename,
            'url':'/web/content?model=omset.report&field=data_file&filename_field=name&id=%s&download=true&filename=%s' % (self.id, filename,),
            'target': 'self'
        }

    def _get_line_omset_company(self,company):
        query = """
        WITH qry AS(
        SELECT
        rc.name,
        date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
        sum(sol.price_total)
        FROM sale_order so
        LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
        LEFT JOIN res_company rc ON rc.id = so.company_id
        LEFT JOIN sale_order_line sol ON sol.order_id = so.id
        WHERE so.state = 'done'
        AND so.date_order + interval '7 hour' BETWEEN %s AND %s
        AND sw.name LIKE %s
        """+company+"""
        AND so.invoice_status = 'invoiced'
        GROUP BY rc.name,weekly
        ORDER BY rc.name,weekly
        ) SELECT * FROM qry
        """
        cr= self.env.cr
        cr.execute(query,(str(self.f_date),str(self.to_date),'%'+self.warehouse+'%'))
        results= cr.dictfetchall()
        return results

    def _get_line_omset_company_per_sales(self,company):
        query = """
        WITH qry AS(
        SELECT
        rp.name AS login,
        INITCAP(ru.login) AS s_name,
        date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
        sum(sol.price_total)
        FROM sale_order so
        LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
        LEFT JOIN res_company rc ON rc.id = so.company_id
        LEFT JOIN res_users ru ON ru.id = so.user_id
        LEFT JOIN res_partner rp ON rp.id = ru.partner_id
        LEFT JOIN sale_order_line sol ON sol.order_id = so.id
        WHERE so.state = 'done'
        AND so.date_order + interval '7 hour' BETWEEN %s AND %s
        AND sw.name LIKE %s
        """+company+"""
        AND so.invoice_status = 'invoiced'
        GROUP BY rp.name,ru.login,weekly
        ORDER BY rp.name,ru.login,weekly
        ) SELECT * FROM qry
        """
        cr= self.env.cr
        cr.execute(query,(str(self.f_date),str(self.to_date),'%'+self.warehouse+'%'))
        results= cr.dictfetchall()
        return results

    def _get_line_omset_company_per_department(self,company):
        query = """
        WITH qry AS(
        SELECT
        rc.name,
        INITCAP(aac.name) AS department,
        date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
        sum(sol.price_total)
        FROM sale_order so
        LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
        LEFT JOIN res_company rc ON rc.id = so.company_id
        LEFT JOIN res_users ru ON ru.id = so.user_id
        LEFT JOIN sale_order_line sol ON sol.order_id = so.id
        LEFT JOIN account_analytic_account aac ON aac.id = sol.analytic_account_so
        WHERE so.state = 'done'
        AND so.date_order + interval '7 hour' BETWEEN %s AND %s
        AND sw.name LIKE %s
        """+company+"""
        AND so.invoice_status = 'invoiced'
        GROUP BY rc.name,aac.name,weekly
        ORDER BY rc.name,aac.name,weekly
        ) SELECT * FROM qry
        """
        cr= self.env.cr
        cr.execute(query,(str(self.f_date),str(self.to_date),'%'+self.warehouse+'%'))
        results= cr.dictfetchall()
        return results

    def _get_line_omset_company_all(self,company):
        query = """
        WITH qry AS(
        SELECT
        rc.name,
        date_trunc('week', so.date_order + interval '7 hour')  AS weekly ,
        sum(sol.price_total)
        FROM sale_order so
        LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
        LEFT JOIN res_company rc ON rc.id = so.company_id
        LEFT JOIN sale_order_line sol ON sol.order_id = so.id
        WHERE so.state = 'done'
        AND so.date_order + interval '7 hour' BETWEEN %s AND %s
        """+company+"""
        AND so.invoice_status = 'invoiced'
        GROUP BY rc.name,weekly
        ORDER BY rc.name,weekly
        ) SELECT * FROM qry
        """
        cr= self.env.cr
        cr.execute(query,(str(self.f_date),str(self.to_date)))
        results= cr.dictfetchall()
        return results