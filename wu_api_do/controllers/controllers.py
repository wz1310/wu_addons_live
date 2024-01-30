import datetime
import json
import requests
import base64

from odoo import http
from odoo.http import request, JsonRequest, Response
from odoo.exceptions import AccessError, AccessDenied
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT,date_utils
from datetime import datetime,timedelta
from odoo import models, fields, api, SUPERUSER_ID, _

def alternative_json_response(self, result=None, error=None):
    if error is not None:
        response = error
    if result is not None:
        response = result
    mime = 'application/json'
    body = json.dumps(response, default=date_utils.json_default)
    return Response(
        body, status=error and error.pop('http_status', 200) or 200,
         headers=[('Content-Type', mime), ('Content-Length', len(body))]
         )

class DOApiPr(http.Controller):

    @http.route("/api/check_do", type="json",auth='none', methods=["POST"], csrf=False)
    def check_do(self, **payload):
        
        request._json_response = alternative_json_response.__get__(request, JsonRequest)
        db_name = request.env['ir.config_parameter'].sudo().search([('key','=','api_db_name')])
        usr_login = request.env['ir.config_parameter'].sudo().search([('key','=','api_login_name')])
        usr_pass = request.env['ir.config_parameter'].sudo().search([('key','=','api_login_pass')])
        db=db_name.value
        login=usr_login.value
        password=usr_pass.value
        request.session.authenticate(db,login,password)
        payload = json.loads(request.httprequest.data)
        hit_date = (payload.get("date"))
        validates = all([hit_date])
        entries = False
        before_date = (datetime.strptime(str(payload['date']), "%d/%m/%Y").date()-timedelta(days=1)).strftime("%Y-%m-%d")
        till_date = (datetime.strptime(str(payload['date']), "%d/%m/%Y").date().strftime("%Y-%m-%d"))
        if payload and validates:
            query ="""WITH cek_do AS (SELECT sp.date_done::DATE,sp.name AS "no_do",sp.origin,rp.name AS "customer",sw.name AS nama_warehouse,sw.id AS id_warehouse, sp.titip AS titipan
            FROM stock_picking sp
            LEFT JOIN res_partner rp ON rp.id = sp.partner_id
            LEFT JOIN stock_picking_type spt ON spt.id = sp.picking_type_id
            LEFT JOIN sale_order so ON so.id = sp.sale_id
            LEFT JOIN stock_warehouse sw ON sw.id = so.warehouse_id
            WHERE sp.date_done::DATE BETWEEN %s AND %s
            AND spt.code = 'outgoing'
            AND sp.state = 'done')
            SELECT * FROM cek_do"""
            # request.env.cr.execute(query,(before_date,till_date,'%SURABAYA',before_date,till_date,))
            request.env.cr.execute(query,(before_date,till_date,))
            result  = request.env.cr.dictfetchall()
            for x in result:
                cv_date = str(datetime.strftime(x["date_done"], "%d-%m-%Y"))
                x['date_done'] = cv_date
            if result:
                respond={'status_code':'00','data': result}
            else:
                respond={'status_code':-99,'status_msg':"Data tidak ada ..."}
        elif not validates:
            respond={'status_code':'-99','status_msg':'Mandatory tidak boleh kosong!'}
        return respond