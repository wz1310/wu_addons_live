odoo.define('stock_barcode_v2.MainMenu', function (require) {
"use strict";

var AbstractAction = require('web.AbstractAction');
var core = require('web.core');
var Dialog = require('web.Dialog');
var Session = require('web.session');

var _t = core._t;

var MainMenu = AbstractAction.extend({
    contentTemplate: 'main_menu',

    events: {
        "click #blogin": function(){
            var tlog = $('#log_in_text').val()
            var plog = $('#log_in_pwd').val()
            var self = this;
            this._rpc({
                model: 'wu.checker',
                method: 'get_login',
                args: [tlog,plog],
            }).then(function (data) {
                var x_data = data
                if (x_data === true){
                    document.cookie = "username=;"
                    self.do_notify(_t("Success"), _t('Login successful'));
                    self.$('#log_in_text').hide();
                    self.$('#log_in_pwd').hide();
                    self.$('#blogin').hide();
                    self.$('.button_operations.btn.btn-block.btn-primary.mb-4.mb-sm-0').show();
                    document.cookie = "username="+tlog+";";
                }
                else{
                    alert("Wrong user id or password ...")
                }
                })
        },
        "click .button_operations": function(){
            var tlog = $('#log_in_text').val()
            this.do_action({
                type: 'ir.actions.act_window',
                res_model: 'stock.picking',
                view_id: 'stock.vpicktree',
                domain: [['checker','=',tlog]],
                views: [[false, 'kanban']],
                target: 'current'})
            // this.do_action('stock_barcode.stock_picking_type_action_kanban_edit');
        },

        "click .button_inventory": function(){
            this.open_inventory();
        },
        "click .o_stock_barcode_menu": function(){
            this.trigger_up('toggle_fullscreen');
            this.trigger_up('show_home_menu');
        },
    },

    init: function(parent, action) {
        this._super.apply(this, arguments);
        this.message_demo_barcodes = action.params.message_demo_barcodes;
    },
    getCookie: function(cname){
        let name = cname + "=";
        let decodedCookie = decodeURIComponent(document.cookie);
        let ca = decodedCookie.split(';');
        for(let i = 0; i <ca.length; i++) {
            let c = ca[i];
            while (c.charAt(0) == ' ') {
                c = c.substring(1);
            }
            if (c.indexOf(name) == 0) {
                return c.substring(name.length, c.length);
            }
        }
        return "";
        
        },

    willStart: function () {
        var self = this;
        return this._super.apply(this, arguments).then(function () {
            return Session.user_has_group('stock.group_stock_multi_locations').then(function (has_group) {
                self.group_stock_multi_location = has_group;
            });
        });
    },

    start: function() {
        var self = this;
        core.bus.on('barcode_scanned', this, this._onBarcodeScanned);
        return this._super().then(function() {
            self.$('.text-left.mb-sm-5.pl-4').after('<div id="log_in"><input id="log_in_text" type="text" placeholder="User ID"/><span><input id="log_in_pwd" style="margin-top:5px;" type="password" placeholder="Password"/></span></div>');
            self.$('#log_in').after('<div><button id="blogin" style="margin-top:5px;" class="btn btn-block btn-primary">Login</button></div>');
            self.$('.button_operations.btn.btn-block.btn-primary.mb-4.mb-sm-0').hide();
            self.$('.button_inventory.btn.btn-block.btn-primary').hide();
            if (self.message_demo_barcodes) {
                self.setup_message_demo_barcodes();
            }
        });
    },

    destroy: function () {
        core.bus.off('barcode_scanned', this, this._onBarcodeScanned);
        this._super();
    },

    setup_message_demo_barcodes: function() {
        var self = this;
        // Upon closing the message (a bootstrap alert), propose to remove it once and for all
        self.$(".message_demo_barcodes").on('close.bs.alert', function () {
            var message = _t("Do you want to permanently remove this message ?\
                It won't appear anymore, so make sure you don't need the barcodes sheet or you have a copy.");
            var options = {
                title: _t("Don't show this message again"),
                size: 'medium',
                buttons: [
                    { text: _t("Remove it"), close: true, classes: 'btn-primary', click: function() {
                        Session.rpc('/stock_barcode/rid_of_message_demo_barcodes');
                    }},
                    { text: _t("Leave it"), close: true }
                ],
            };
            Dialog.confirm(self, message, options);
        });
    },

    _onBarcodeScanned: function(barcode) {
        var self = this;
        if (!$.contains(document, this.el)) {
            return;
        }
        Session.rpc('/stock_barcode/scan_from_main_menu', {
            barcode: barcode,
        }).then(function(result) {
            if (result.action) {
                self.do_action(result.action);
            } else if (result.warning) {
                self.do_warn(result.warning);
            }
        });
    },

    open_inventory: function() {
        var self = this;
        return this._rpc({
                model: 'stock.inventory',
                method: 'open_new_inventory',
            })
            .then(function(result) {
                self.do_action(result);
            });
    },
});

core.action_registry.add('stock_barcode_main_menu_v2', MainMenu);

return {
    MainMenu: MainMenu,
};

});
