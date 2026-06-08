from odoo import models, api, _
from odoo.exceptions import ValidationError
import base64
from io import BytesIO
try:
    from odoo.tools.misc import xlsxwriter
except ImportError:
    import xlsxwriter

class WizardReportOmsetInherit(models.TransientModel):
    _inherit = 'omset.report'

    # ==========================================
    # 1. OVERRIDE QUERY (Dibuat Urut & Konsisten)
    # ==========================================
    def _get_line_omset_company(self, company):
        print("ÏNI INHERITNYAAAAAAAAAAAAAAAAAAAAA")
        query = """
        WITH qry AS (
            SELECT
                rc.name,
                TO_CHAR(date_trunc('week', so.date_order + interval '7 hour'), 'IW') AS weekly,
                sum(sol.price_total) as sum
            FROM sale_order so
            LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
            LEFT JOIN res_company rc ON rc.id = so.company_id
            LEFT JOIN sale_order_line sol ON sol.order_id = so.id
            WHERE so.state = 'done'
            AND so.date_order + interval '7 hour' BETWEEN %s AND %s
            AND sw.name LIKE %s
            """+company+"""
            AND so.invoice_status = 'invoiced'
            GROUP BY rc.name, weekly
            ORDER BY rc.name, weekly
        ) SELECT * FROM qry
        """
        cr = self.env.cr
        cr.execute(query, (str(self.f_date), str(self.to_date), '%' + (self.warehouse or '') + '%'))
        return cr.dictfetchall()

    def _get_line_omset_company_per_sales(self, company):
        query = """
        WITH qry AS (
            SELECT
                rp.name AS login,
                ru.login AS s_name,
                TO_CHAR(date_trunc('week', so.date_order + interval '7 hour'), 'IW') AS weekly,
                sum(sol.price_total) as sum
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
            GROUP BY rp.name, ru.login, weekly
            ORDER BY rp.name, weekly
        ) SELECT * FROM qry
        """
        cr = self.env.cr
        cr.execute(query, (str(self.f_date), str(self.to_date), '%' + (self.warehouse or '') + '%'))
        return cr.dictfetchall()

    def _get_line_omset_company_per_department(self, company):
        query = """
        WITH qry AS (
            SELECT
                rc.name,
                INITCAP(aac.name) AS department,
                TO_CHAR(date_trunc('week', so.date_order + interval '7 hour'), 'IW') AS weekly,
                sum(sol.price_total) as sum
            FROM sale_order so
            LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
            LEFT JOIN res_company rc ON rc.id = so.company_id
            LEFT JOIN sale_order_line sol ON sol.order_id = so.id
            LEFT JOIN account_analytic_account aac ON aac.id = sol.analytic_account_so
            WHERE so.state = 'done'
            AND so.date_order + interval '7 hour' BETWEEN %s AND %s
            AND sw.name LIKE %s
            """+company+"""
            AND so.invoice_status = 'invoiced'
            GROUP BY rc.name, aac.name, weekly
            ORDER BY rc.name, aac.name, weekly
        ) SELECT * FROM qry
        """
        cr = self.env.cr
        cr.execute(query, (str(self.f_date), str(self.to_date), '%' + (self.warehouse or '') + '%'))
        return cr.dictfetchall()

    def _get_line_omset_company_all(self, company):
        query = """
        WITH qry AS (
            SELECT
                rc.name,
                TO_CHAR(date_trunc('week', so.date_order + interval '7 hour'), 'IW') AS weekly,
                sum(sol.price_total) as sum
            FROM sale_order so
            LEFT JOIN stock_warehouse sw ON so.warehouse_id = sw.id
            LEFT JOIN res_company rc ON rc.id = so.company_id
            LEFT JOIN sale_order_line sol ON sol.order_id = so.id
            WHERE so.state = 'done'
            AND so.date_order + interval '7 hour' BETWEEN %s AND %s
            """+company+"""
            AND so.invoice_status = 'invoiced'
            GROUP BY rc.name, weekly
            ORDER BY rc.name, weekly
        ) SELECT * FROM qry
        """
        cr = self.env.cr
        cr.execute(query, (str(self.f_date), str(self.to_date)))
        return cr.dictfetchall()


    # ==========================================
    # 2. OVERRIDE EXCEL (Dibuat Otomatis Dinamis)
    # ==========================================
    def generate_excel(self, data_o, data_s, data_d, data_call):
        fp = BytesIO()
        workbook = xlsxwriter.Workbook(fp)
        worksheet = workbook.add_worksheet('Omzet %s' % (str(self.to_date.strftime('%B %Y'))))
        
        # Ekstrak semua kode minggu unik yang ada di data (Bisa otomatis dapat 4, 5, atau 6 minggu)
        all_weeks = sorted(list(set(
            [str(x['weekly']) for x in data_o] + 
            [str(x['weekly']) for x in data_s] + 
            [str(x['weekly']) for x in data_d] + 
            [str(x['weekly']) for x in data_call]
        )))
        
        if not all_weeks:
            raise ValidationError(_("Data minggu tidak terbaca."))

        # Mapping Nomor Kolom dinamis berdasarkan jumlah minggu
        # Kolom B (1) adalah Label, Kolom C (2) adalah Minggu ke-1, dst.
        week_col_map = {}
        col_idx = 2
        for w_code in all_weeks:
            week_col_map[w_code] = col_idx
            col_idx += 1
        
        total_col_idx = col_idx  # Kolom setelah semua minggu selesai ditulis digunakan untuk Total

        # ========== Format Style ==============
        header_table_0 = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True,'font_name':'Arial','font_size':12})
        header_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True,'border':1,'font_name':'Arial','font_size':12,'bg_color':'#c5ddfa'})
        tot_table = workbook.add_format({'bold':True,'valign':'vcenter','align':'left','text_wrap':True,'border':1,'font_name':'Arial','font_size':12,'bg_color':'#c5ddfa'})
        tot_table.set_num_format('Rp #,##0.00')
        tot_table1 = workbook.add_format({'bold':True,'valign':'vcenter','align':'center','text_wrap':True,'border':1,'font_name':'Arial','font_size':12,'bg_color':'#c5ddfa'})
        tot_table1.set_num_format('Rp #,##0.00')
        tot_table_o = workbook.add_format({'valign':'vcenter','align':'left','text_wrap':True,'border':1,'font_name':'Arial','font_size':12,'bg_color':'#c5ddfa'})
        tot_table_o.set_num_format('Rp #,##0.00')
        body_table = workbook.add_format({'align':'left','valign':'vcenter','font_size':12,'font_name':'Arial'})
        body_table.set_num_format('Rp #,##0.00')

        # Set Lebar Kolom Dinamis
        worksheet.set_column(1, total_col_idx, 26)
        worksheet.set_default_row(18)
        
        # Merge Header Title mengikuti jumlah total kolom yang ada secara otomatis
        end_letter = xlsxwriter.utility.xl_col_to_name(total_col_idx)
        worksheet.merge_range('B1:%s2' % end_letter, "OMZET CV. WUJUD UNGGUL ( %s )\n %s." % (self.warehouse or '', self.to_date.strftime('%B %Y')), header_table_0)

        # Fungsi Helper untuk merender struktur tabel dinamis
        def draw_dynamic_table(start_row, title_label, header_data, group_field, is_nested=False, nested_companies=None):
            row = start_row
            # 1. Tulis Header Laporan (Kolom Kategori & Kolom Minggu Dinamis)
            worksheet.write(row, 1, title_label, header_table)
            for idx, w_code in enumerate(all_weeks):
                worksheet.write(row, week_col_map[w_code], 'Week %s' % (idx + 1), header_table)
            worksheet.write(row, total_col_idx, 'Total', header_table)
            row += 1

            start_data_row = row

            if is_nested and nested_companies:
                # Untuk tabel departemen per-perusahaan
                for comp in nested_companies:
                    worksheet.merge_range(row, 1, row, total_col_idx, comp, tot_table1)
                    row += 1
                    
                    # Ambil daftar departemen unik di company ini
                    unique_items = sorted(list(set([x[group_field] for x in header_data if x.get('name') == comp and x.get(group_field)])))
                    for item in unique_items:
                        worksheet.write(row, 1, item, tot_table_o if title_label == 'Salesperson' else body_table)
                        
                        # Tulis data per minggu
                        for w_code in all_weeks:
                            val = sum([x['sum'] for x in header_data if x.get(group_field) == item and x.get('name') == comp and str(x['weekly']) == w_code])
                            worksheet.write(row, week_col_map[w_code], val, body_table)
                        
                        # Rumus Sum Horizontal dinamis
                        start_cell = xlsxwriter.utility.xl_rowcol_to_cell(row, 2)
                        end_cell = xlsxwriter.utility.xl_rowcol_to_cell(row, total_col_idx - 1)
                        worksheet.write_formula(row, total_col_idx, '=SUM(%s:%s)' % (start_cell, end_cell), body_table)
                        row += 1
            else:
                # Untuk tabel datar (Company / Sales)
                unique_items = sorted(list(set([x[group_field] for x in header_data if x.get(group_field)])))
                for item in unique_items:
                    worksheet.write(row, 1, item, tot_table_o if title_label == 'Salesperson' else body_table)
                    
                    for w_code in all_weeks:
                        val = sum([x['sum'] for x in header_data if x.get(group_field) == item and str(x['weekly']) == w_code])
                        worksheet.write(row, week_col_map[w_code], val, body_table)
                    
                    start_cell = xlsxwriter.utility.xl_rowcol_to_cell(row, 2)
                    end_cell = xlsxwriter.utility.xl_rowcol_to_cell(row, total_col_idx - 1)
                    worksheet.write_formula(row, total_col_idx, '=SUM(%s:%s)' % (start_cell, end_cell), body_table)
                    row += 1

            # 2. Tulis Baris Total Paling Bawah (Rumus Vertikal)
            worksheet.write(row, 1, 'Total', tot_table)
            for w_code in all_weeks:
                col_letter = xlsxwriter.utility.xl_col_to_name(week_col_map[w_code])
                # Menghitung formula SUM dari baris pertama data hingga baris terakhir sebelum total
                # Note: jika ada merge_range (nested), baris teks company ikut terhitung SUM namun nilainya 0 (aman)
                worksheet.write_formula(row, week_col_map[w_code], '=SUM(%s%s:%s%s)' % (col_letter, start_data_row + 1, col_letter, row), tot_table)
            
            # Rumus Pojok Kanan Bawah (Grand Total)
            tot_start_letter = xlsxwriter.utility.xl_col_to_name(2)
            tot_end_letter = xlsxwriter.utility.xl_col_to_name(total_col_idx - 1)
            worksheet.write_formula(row, total_col_idx, '=SUM(%s%s:%s%s)' % (tot_start_letter, row + 1, tot_end_letter, row + 1), tot_table)
            
            return row + 3 # Kembalikan index baris baru untuk jeda tabel berikutnya

        # --- DRAW TABEL 1: COMPANY ---
        current_row = draw_dynamic_table(3, 'Company', data_o, 'name')

        # --- DRAW TABEL 2: SALESPERSON ---
        current_row = draw_dynamic_table(current_row, 'Salesperson', data_s, 'login')

        # --- DRAW TABEL 3: DEPARTMENT ---
        comp_lists = sorted(list(set([x['name'] for x in data_d if x.get('name')])))
        current_row = draw_dynamic_table(current_row, 'Departement', data_d, 'department', is_nested=True, nested_companies=comp_lists)

        # --- DRAW TABEL 4: GRAND TOTAL ALL COMPANY ---
        worksheet.merge_range(current_row, 1, current_row + 1, total_col_idx, "OMZET CV. WUJUD UNGGUL\n %s." % (self.to_date.strftime('%B %Y')), header_table_0)
        current_row += 3
        current_row = draw_dynamic_table(current_row, 'Company', data_call, 'name')

        # ========== SAVE & DOWNLOAD ==========
        workbook.close()
        out = base64.b64encode(fp.getvalue())
        fp.close()
        filename = ('Report Omset.xlsx')
        return self.set_data_excel(out, filename)