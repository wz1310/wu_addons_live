odoo.define('wu_wz_js_extend.Menu', function (require) {
"use strict";

var config = require('web.config');
var core = require('web.core');
var dom = require('web.dom');
var Widget = require('web.Widget');
var SystrayMenu = require('web.SystrayMenu');
var UserMenu = require('web.UserMenu');

UserMenu.prototype.sequence = 0; // force UserMenu to be the right-most item in the systray
// SystrayMenu.Items.push(UserMenu);

var QWeb = core.qweb;

var menus = require('web_enterprise.Menu');

var HomeMenus = menus.include({
    _trigger_menu_clicked: function(menu_id, action_id) {
        // alert("menu_id"+menu_id)
        var self = this;
        self._rpc({
            model: 'wu.restric',
            method: 'check_restric',
            args: [menu_id],
        }).then(function (data) {
            var x_data = data
            if (x_data != ''){
                self._rpc({
                    model: 'wu.restric',
                    method: 'akses',
                    args: [[]]
                })
            }
            else{
                self.trigger_up('menu_clicked', {
                id: menu_id,
                action_id: action_id,
                previous_menu_id: self.current_secondary_menu || self.current_primary_menu,
            })
            }
        })
    },
});

});
