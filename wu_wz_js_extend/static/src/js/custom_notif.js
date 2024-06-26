odoo.define('wu_wz_js_extend.HomeMenu', function (require) {
"use strict";

var config = require('web.config');
var core = require('web.core');
var utils = require('web.utils');
var Widget = require('web.Widget');

var QWeb = core.qweb;
var NBR_ICONS = 6;

var homes = require('web_enterprise.HomeMenu');

var HomeMenus = homes.include({
    _openMenu: function (menu) {
        var self = this;
        self._rpc({
            model: 'wu.restric',
            method: 'check_restric',
            args: [menu.id],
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
                self.trigger_up(menu.is_app ? 'app_clicked' : 'menu_clicked', {
                    menu_id: menu.id,
                    action_id: menu.action,
                });
                if (!menu.is_app) {
                    core.bus.trigger('change_menu_section', menu.menu_id);
                    }
            }
            })
    },
    _render: function () {
        this.$menuSearch.toggleClass('o_bar_hidden', !this._state.isSearching);
        this.$mainContent.html(QWeb.render('HomeMenu.Content', { widget: this }));
        var $focused = this.$mainContent.find('.o_focused');
        var self = this;
        self._rpc({
            model: 'sj.manual',
            method: 'get_overdue',
            args: [[]],
        }).then(function (data) {
            var x_data = data
            if (x_data != ''){
                $('.alert.alert-warning.alert-dismissible.fade.show').hide()
                $('.o_menu_search.o_bar_hidden.d-none.d-md-flex').after("<div class='alert alert-warning alert-dismissible fade show' role='alert'>Silahkan lakukan validasi terlebih dahulu surat jalan manual berikut :<br><strong>"+x_data+"</strong></br><button type='button' class='close' data-dismiss='alert'>x</button></div>");
            }
        })
        self._rpc({
            model: 'ir.config_parameter',
            method: 'search_read',
            domain: [['key', '=', 'notif_all']],
            limit: 1,
        }).then(function (data) {
            var x_data = ''
            if (data != ''){
                x_data = data[0]['value']
            }
            console.log(x_data)
            if (x_data != ''){
                $('marquee').hide()
                $('.o_main_navbar').after("<marquee bgcolor='white'>"+x_data+"</marquee>");
            }
            else{
                $('marquee').hide()
            }
        })
        if ($focused.length && !config.device.isMobile) {
            if (!this._state.isComposing) {
                $focused.focus();
            }
            this.$el.scrollTo($focused, {offset: {top:-0.5*this.$el.height()}});
        }

        var offset = window.innerWidth -
                        (this.$mainContent.offset().left * 2 + this.$mainContent.outerWidth());
        if (offset) {
            this.$el.css('padding-left', "+=" + offset);
        }
    },
});

});
