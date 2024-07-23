odoo.define('wu_wz_create_restric.Crrestric', function (require) {
"use strict";

var core = require('web.core');
var config = require('web.config');
var BasicController = require('web.BasicController');
var DataExport = require('web.DataExport');
var Dialog = require('web.Dialog');
var ListConfirmDialog = require('web.ListConfirmDialog');
var Sidebar = require('web.Sidebar');

var _t = core._t;
var qweb = core.qweb;

var restric = require('web.ListController');

var m_rest = restric.include({
	_onCreateRecord: function (ev) {
        var self = this;
        self._rpc({
            model: 'wu_cr.restric',
            method: 'check_restric',
            args: [this.modelName],
        }).then(function (data) {
            var x_data = data
            if (x_data != ''){
                self._rpc({
                    model: 'wu.restric',
                    method: 'akses',
                    args: [[self.modelName]]
                })
            }
            else{
                if (ev) {
                    ev.stopPropagation();
                    }
                var state = self.model.get(self.handle, {raw: true});
                if (self.editable && !state.groupedBy.length) {
                    self._addRecord(self.handle);
                    } else {
                        self.trigger_up('switch_view', {view_type: 'form', res_id: undefined});
                    }
            }
        })
        // we prevent the event propagation because we don't want this event to
        // trigger a click on the main bus, which would be then caught by the
        // list editable renderer and would unselect the newly created row
        // if (ev) {
        //     ev.stopPropagation();
        // }
        // var state = this.model.get(this.handle, {raw: true});
        // if (this.editable && !state.groupedBy.length) {
        //     this._addRecord(this.handle);
        // } else {
        //     this.trigger_up('switch_view', {view_type: 'form', res_id: undefined});
        // }
    }
});
});