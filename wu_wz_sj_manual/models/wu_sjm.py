# -*- coding: utf-8 -*-
from odoo import models, fields, api, SUPERUSER_ID, _
from odoo.exceptions import UserError,ValidationError,RedirectWarning,AccessError
from datetime import timedelta
import re
import datetime,json

import logging,base64
_logger = logging.getLogger(__name__)


class SJManual(models.Model):
    _name = 'sj.manual'
    _description = 'Surat Jalan Manual'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string="Reference", required=True,
                       track_visibility='onchange', default="New")
    date_done = fields.Datetime('Date')
    # date_order = fields.Datetime(
    #     string='Date', track_visibility='onchange', default=lambda self: self._default_date())
    # user_id = fields.Many2one('res.users', string='Request By', required=True,
    #                           track_visibility='onchange', default=lambda self: self.env.user)
    # employee_id = fields.Many2one(
    #     'hr.employee', compute='_compute_employee_id', track_visibility='onchange')
    # department_id = fields.Many2one(
    #     related='employee_id.department_id', track_visibility='onchange')
    # is_asset = fields.Boolean(
    #     string='Asset', default=False, track_visibility='onchange')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('to_approve', 'Waiting Approval'),
        ('approved', 'Approved'),
        ('done', 'Done'),
        ('rejected', 'Cancel')
    ], string='State', default='draft', required=True, track_visibility='onchange')
    partner_id = fields.Many2one(
        'res.partner', string='Customer',
        domain="[('company_id', '=', company_id)]")
    company_id = fields.Many2one('res.company', 'Company', required=True, index=True, default=lambda self: self.env.company)
    warehouse_id = fields.Many2one('stock.warehouse',domain="[('company_id','in',[company_id,False])]")
    sj_line_ids = fields.One2many('sj.manual.line','sj_manual_id', string="SJ Manual Line")
    so_ids_count = fields.Integer(
        compute="_compute_so_ids_count", string="PO Count")
    mg_apv = fields.Boolean()
    note = fields.Text(string="Note")
    manager = fields.Many2one('res.users',string="Manager")
    # line_ids = fields.One2many('purchase.request.line', 'purchase_request_id',
    #                            string='Purchase Request Line', track_visibility='onchange')
    # company_id = fields.Many2one('res.company', string='Company', required=True,
    #                              default=lambda self: self.env.company.id, track_visibility='onchange')

    # purchase_ids = fields.Many2many(
    #     'purchase.order', compute="_compute_purchase_ids", string="Purchases", compute_sudo=True)
    # purchase_ids_count = fields.Integer(
    #     compute="_compute_purchase_ids_count", string="PO Count")
    # purchase_order_type = fields.Selection([('bahan_baku', 'PO BAHAN BAKU PRODUKSI'),
    #                                         ('bahan_pendukung',
    #                                          'PO BAHAN PENDUKUNG PRODUKSI'),
    #                                         ('asset', 'PO ASSET'),
    #                                         ('barang_khusus', 'PO BARANG KHUSUS'),
    #                                         ('operasional', 'PO OPERATIONAL'),
    #                                         ('amdk', 'PO AMDK & BVG '),
    #                                         ('lain', 'PO LAIN LAIN')
    #                                         ], string="Order Kategori")

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['manager'] = self.env['apv.sjm'].search([('name','=',self.env.user.id)]).manager.id
        result = super(SJManual, self).create(vals)
        return result

    def unlink(self):
        for x in self:
            if x.state not in ('draft','rejected'):
                raise UserError(_('You cannot delete this record'))
        return super(SJManual, self).unlink()

    def copy(self, default=None):
        new_sjm = super(SJManual, self).copy(default=default)
        new_sjm.state = 'draft'
        new_sjm.date_done = False
        new_sjm.name ='New'
        new_sjm.mg_apv = False
        new_sjm.sj_line_ids = self.sj_line_ids
        return new_sjm

    def get_overdue(self):
        query = """SELECT name FROM "sj_manual" WHERE date_done::DATE < NOW()::DATE AND state in ('approved') AND create_uid ="""+str(int(self.env.user.id))+""" """
        cr= self.env.cr
        cr.execute(query,())
        result= cr.fetchall()
        # overdue = self.env['sj.manual'].search([('create_uid','=',self.env.user.id),('date_done','<',fields.Datetime.now())])
        return result

    def _compute_so_ids_count(self):
        for rec in self:
            rec.so_ids_count = len(rec.env['sale.order'].search([('no_sj_manual', '=', self.id)]))

    def button_cancel(self):
        self.state = 'rejected'

    def button_draft(self):
        self.state = 'draft'
        self.mg_apv = False

    def button_to_approve(self):
        self.state = 'to_approve'

    def button_approved(self):
        self.mg_apv = True
        msgs = []
        msgs.append("Manager Approved")
        self.message_post(body=msgs[0])

    def button_acc_approved(self):
        self.date_done = fields.Datetime.now()
        self.state = 'approved'
        if self.name == _('New'):
            self.name = self.env['ir.sequence'].with_context(force_company=self.env.company.id).next_by_code(
                'wu.sjm') or _('New')

    def button_done(self):
        new_so = self.env['sale.order'].sudo().create({
            'partner_id':self.partner_id.id,
            'customer_state':self.partner_id.state_id.name,
            'customer_city':self.partner_id.city,
            'no_sj_manual':self.id,
            'warehouse_id':self.warehouse_id.id
            })
        if new_so:
            for x in self.sj_line_ids:
                new_so.sudo().write({
                    'order_line':[(0, 0,{
                        'product_id': x.product_id.id
                        })]
                    })
        self.state = 'done'

    def action_view_so_sjm(self):
        self.ensure_one()
        return {
        'type': 'ir.actions.act_window',
        'name': 'Sale Order',
        'view_mode': 'tree,form',
        'res_model': 'sale.order',
        'domain': [('no_sj_manual', '=', self.id)],
        'context': "{'create': False}"
        }


class SJManualLine(models.Model):
    _name = 'sj.manual.line'
    _description = 'Surat Jalan Manual Line'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    sj_manual_id = fields.Many2one(
        'sj.manual', string='SJ Manual', track_visibility='onchange')
    product_id = fields.Many2one(
        'product.product', string='Product', domain="[('sale_ok', '=', True), '|', ('company_id', '=', False), ('company_id', '=', parent.company_id)]",
        change_default=True, ondelete='restrict', check_company=True)
    name = fields.Text(string='Description', required=True)
    product_uom_qty = fields.Float(string='Quantity', digits='Product Unit of Measure', required=True, default=1.0)
    product_uom = fields.Many2one('uom.uom', string='Unit of Measure',related='product_id.uom_id')
    product_uom_category_id = fields.Many2one(related='product_id.uom_id.category_id', readonly=True)

    @api.onchange('product_id')
    def product_id_change(self):
        for x in self:
            x.name = ''
            if x.product_id:
                x.name = '['+x.product_id.default_code+']'+' '+x.product_id.name


class InherSaleOrder(models.Model):
    _inherit = 'sale.order'

    no_sj_manual = fields.Many2one('sj.manual')
    sj_ids_count = fields.Integer(compute="_compute_sj_ids_count", string="SJM Count")

    def _compute_sj_ids_count(self):
        for rec in self:
            rec.sj_ids_count = len(rec.env['sale.order'].search([('id', '=', self.no_sj_manual.id)]))

    def action_view_so_sjm(self):
        self.ensure_one()
        return {
        'type': 'ir.actions.act_window',
        'name': 'Surat Jalan Manual',
        'view_mode': 'tree,form',
        'res_model': 'sj.manual',
        'domain': [('id', '=', self.no_sj_manual.id)],
        'context': "{'create': False}"
        }


class MasterApvSJM(models.Model):
    _name = 'apv.sjm'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Many2one('res.users',string='User')
    manager = fields.Many2one('res.users',string='Manager')