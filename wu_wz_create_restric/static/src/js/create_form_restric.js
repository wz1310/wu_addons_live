odoo.define('wu_wz_create_restric.Crfrrestric', function (require) {
"use strict";

var BasicController = require('web.BasicController');
var core = require('web.core');
var Dialog = require('web.Dialog');
var dialogs = require('web.view_dialogs');
var Sidebar = require('web.Sidebar');

var _t = core._t;
var qweb = core.qweb;

var frrestric = require('web.FormController');

var m_rest = frrestric.include({
	_onCreate: function () {
		var self = this;
        self._rpc({
            model: 'wu_cr.restric',
            method: 'check_restric',
            args: [self.modelName],
        }).then(function (data) {
            var x_data = data
            if (x_data != ''){
                self._rpc({
                    model: 'wu_cr.restric',
                    method: 'akses',
                    args: [[self.modelName]]
                })
            }
            else{
            	self.createRecord();
            }
        })
    }

});
});