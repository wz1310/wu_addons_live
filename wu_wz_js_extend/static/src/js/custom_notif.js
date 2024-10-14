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
            if (x_data != ''){
                $('marquee').hide()
                $('.o_main_navbar').after("<marquee bgcolor='white'>"+x_data+"</marquee>");
            }
            else{
                $('marquee').hide()
            }
        })
        self._rpc({
            model: 'wu.sc.notif',
            method: 'cek_active',
            args: [[]],
        }).then(function (data) {
            if (data == 1){
                self._rpc({
                    model: 'wu.sales.target',
                    method: 'calc_target',
                    args: [[]],
                }).then(function (data) {
                    if (data[1]<data[0] || data[1]==0 && data[0]==0 || data[2]<=0){
                    // $('.o_home_menu').after('<style>.o_home_menu {display: none;}</style>')
                        $('.o_main_navbar').after(
                            '<div class="blockUI blockOverlay" style="z-index: 1100; border: none;margin: 0px;'+
                            'padding: 0px;width: 100%; height: 100%; top: 0px; left: 0px;'+
                            'background-color: rgb(0, 0, 0); opacity: 0.6; position: fixed;"></div>'+
                            '<div class="blockUI blockMsg blockPage" style="z-index: 1111;'+
                            'position: fixed; padding: 0px; margin: 0px; width: 45%; top: 25%; left: 25%;'+
                            'text-align: center; color: rgb(0, 0, 0);'+
                            'border: 0px;">'+
                            '<div class="openerp oe_blockui_spin_container"style="background-color: transparent;">'+
                            '<div class="top-center"><p class="p1">Target vs Pencapaian anda <br>bulan ini</br></p></div>'+
                            '<div class="cr"><img class="ima" src="/wu_wz_js_extend/static/src/img/images1.gif"/></div>'+
                            '<div><button class="okbt">X</button></div>'+
                            '<div class="centered"><h1 class="hone">'+data[2].toFixed(0)+'%</h1></div>'+
                            '<div class="bottom-left"><p class="p0">Target'+'<br>'+`${data[0].toLocaleString("id-ID")}`+'</br></p></div>'+
                            '<div class="bottom-right"><p class="p0">Pencapaian'+'<br>'+`${data[1].toLocaleString("id-ID")}`+'</br></p></div>'+
                            '<div class="bottom-center"><button type="button" class="btn_1">View detail</button></div>'+
                            // '<div class="bottom-left-d"><p style="font-size:2vw;color:white;">100.000.000</p></div>'+
                            // '<div class="bottom-right-d"><p style="font-size:2vw;color:white;">70.000.000</p></div>'+
                            '<style>.cr {position: relative;text-align: center;color: white;}'+
                            '.ima{width:50%;}'+
                            '.hone{font-size:5vw;color:white;}'+
                            '.p0 {font-size:2vw;color:white;}'+
                            '.p1 {font-size:2vw;color:white;}'+
                            '.centered {position: absolute;top: 50%;left: 50%;transform: translate(-50%, -50%);}'+
                            '.bottom-left {position:absolute;top: 80%;left: 8%;}'+
                            '.bottom-right {position:absolute;top: 80%;left: 70%;}'+
                            '.bottom-center {position:absolute;top: 115%;left: 39%;}'+
                            '.top-center {position:absolute;top: -25%;left:22%;color: white;}'+
                            // '.btn {color: white;border-radius:10px;}'+
                            '.btn_1{display: inline-block;outline: 0;border: 0;cursor: pointer;will-change: box-shadow,'+
                            'transform;background: radial-gradient( 100% 100% at 100% 0%, #FF971D 0%, #FFC076 100% );'+
                            'box-shadow: 0px 2px 4px rgb(45 35 66 / 40%), 0px 7px 13px -3px rgb(45 35 66 / 30%),'+
                            'inset 0px -3px 1 / 50%);padding: 0 32px;border-radius: 6px;color: #fff;'+
                            'height: 25px;font-size: 90%;width:100%;text-shadow: 0 1px 0 rgb(0 0 0 / 40%);'+
                            'transition: box-shadow 0.15s ease,transform 0.15s ease;}'+
                            '.btn_1:hover {box-shadow: 0px 4px 8px rgb(45 35 66 / 40%),'+
                            '0px 7px 13px -3px rgb(45 35 66 / 30%), inset 0px ;transform: translateY(-2px);'+
                            '}.btn_1:active{box-shadow: inset 0px 3px 7px #FFFC1D;transform: translateY(2px);}'+
                            // '.bottom-left-d {position:absolute;top: 90%;left: 5%;}'+
                            // '.bottom-right-d {position:absolute;top: 90%;left: 75%;}'+
                            '.okbt {position:absolute;top: -22%;left: 90%;}'+
                            '</style>'+
                            '</div>'+
                            '<style>'+
                            '@media only screen and (max-width: 600px) {p {font-size:3.6vw;color:white;}'+
                            '.p1 {font-size:3.6vw;color:white;}'+
                            '.p0 {font-size:3.6vw;color:white;}'+
                            '.btn_1 {width:100%;font-size: 80%;padding:5px;}'+
                            '.cr {position: relative;text-align: center;color: white;}'+
                            '.bottom-center {position:absolute;top: 125%;left: 32%;}'+
                            '.okbt {position:absolute;top: -30%;left: 110%;}'+
                            '.top-center {position:absolute;top: -30%;left:3%;}'+
                            '.bottom-left {position:absolute;top: 80%;left: -20%;}'+
                            '.ima{width:80%;}'+
                            '.hone{font-size:8vw;color:white;}'+                    
                            '.bottom-right {position:absolute;top: 80%;left: 85%;}}'+
                            '.okbt {text-align: center;cursor: pointer;'+
                            'outline: none;color: #fff;background-color: red;border: none;border-radius: 15px;'+
                            'box-shadow: 0 9px #999;}.okbt:hover {background-color: yellow}.okbt:active {'+
                            'background-color: yellow;box-shadow: 0 5px #666;transform: translateY(4px);}'+
                            '</style>'+
                            '</div>'
                            )
                        const close = document.querySelector(".okbt");
                        const view_rp = document.querySelector(".btn_1");
                        close.addEventListener("click", () => {
                            $('.blockUI.blockOverlay').hide()
                            $('.openerp.oe_blockui_spin_container').hide()
                            self._rpc({
                                model: 'wu.sc.notif',
                                method: 'inactive',
                                args: [[]],
                            });
                        });
                        view_rp.addEventListener("click", () => {
                            $('.blockUI.blockOverlay').hide()
                            $('.openerp.oe_blockui_spin_container').hide()
                            self.do_action({
                                type: 'ir.actions.client',
                                name: 'Target Vs Pencapaian',
                                tag: 'account_report',
                                // target:'current',
                                ignore_session: 'both',
                                context: {model:'target.pencapaian.custom'}
                        });
                            self._rpc({
                                model: 'wu.sc.notif',
                                method: 'inactive',
                                args: [[]],
                            });
                        });
                    }
                    // akhir if persen    
                    if (data[1]>=data[0] && data[1]>0 && data[2]>0){
                        $('.o_main_navbar').after(
                        '<div class="blockUI blockOverlay" style="z-index: 1100; border: none;margin: 0px;'+
                        'padding: 0px;width: 100%; height: 100%; top: 0px; left: 0px;'+
                        'background-color: rgb(0, 0, 0); opacity: 0.6; position: fixed;"></div>'+
                        '<div class="blockUI blockMsg blockPage" style="z-index: 1111;'+
                        'position: fixed; padding: 0px; margin: 0px; width: 45%; top: 25%; left: 25%;'+
                        'text-align: center; color: rgb(0, 0, 0);'+
                        'border: 0px;">'+
                        '<div class="openerp oe_blockui_spin_container"style="background-color: transparent;">'+
                        '<div class="top-center"><p class="p1">Target vs Pencapaian anda <br>bulan ini</br></p></div>'+
                        '<div class="cr"><img class="ima" src="/wu_wz_js_extend/static/src/img/f0.gif"/></div>'+
                        '<div class="f1"><img class="imaf1" src="/wu_wz_js_extend/static/src/img/f3.gif"/></div>'+
                        '<div class="f2"><img class="imaf2" src="/wu_wz_js_extend/static/src/img/f2.gif"/></div>'+
                        '<div class="f3"><img class="ima" src="/wu_wz_js_extend/static/src/img/f4.gif"/></div>'+
                        '<div><button class="okbt">X</button></div>'+
                        '<div class="centered"><h1 class="hone">'+data[2].toFixed(0)+'%</h1></div>'+
                        '<div class="bottom-left"><p class="p0">Target'+'<br>'+`${data[0].toLocaleString("id-ID")}`+'</br></p></div>'+
                        '<div class="bottom-right"><p class="p0">Pencapaian'+'<br>'+`${data[1].toLocaleString("id-ID")}`+'</br></p></div>'+
                        '<div class="bottom-center"><button type="button" class="btn_1">View detail</button></div>'+
                        // '<div class="bottom-left-d"><p style="font-size:2vw;color:white;">100.000.000</p></div>'+
                        // '<div class="bottom-right-d"><p style="font-size:2vw;color:white;">70.000.000</p></div>'+
                        '<style>.cr {position: relative;text-align: center;color: white;}'+
                        '.ima{width:50%;}'+
                        '.imaf1{width:40%;}'+
                        '.imaf2{width:100%;}'+
                        '.hone{font-size:5vw;color:white;}'+
                        '.p0 {font-size:2vw;color:white;}'+
                        '.p1 {font-size:2vw;color:white;}'+
                        '.centered {position: absolute;top: 50%;left: 50%;transform: translate(-50%, -50%);}'+
                        '.f1 {position:absolute;top: 20%;left: -10%;}'+
                        '.f2 {position:absolute;top: 20%;left: 33%;}'+
                        '.f3 {position:absolute;top: 24%;left: 40%;}'+
                        '.bottom-left {position:absolute;top: 80%;left: 8%;}'+
                        '.bottom-right {position:absolute;top: 80%;left: 70%;}'+
                        '.bottom-center {position:absolute;top: 110%;left: 39%;}'+
                        '.top-center {position:absolute;top: -25%;left:22%;color: white;}'+
                        // '.btn {color: white;border-radius:10px;}'+
                        '.btn_1{display: inline-block;outline: 0;border: 0;cursor: pointer;will-change: box-shadow,'+
                        'transform;background: radial-gradient( 100% 100% at 100% 0%, #FF971D 0%, #FFC076 100% );'+
                        'box-shadow: 0px 2px 4px rgb(45 35 66 / 40%), 0px 7px 13px -3px rgb(45 35 66 / 30%),'+
                        'inset 0px -3px 1 / 50%);padding: 0 32px;border-radius: 6px;color: #fff;'+
                        'height: 25px;font-size: 90%;width:100%;text-shadow: 0 1px 0 rgb(0 0 0 / 40%);'+
                        'transition: box-shadow 0.15s ease,transform 0.15s ease;}'+
                        '.btn_1:hover {box-shadow: 0px 4px 8px rgb(45 35 66 / 40%),'+
                        '0px 7px 13px -3px rgb(45 35 66 / 30%), inset 0px ;transform: translateY(-2px);'+
                        '}.btn_1:active{box-shadow: inset 0px 3px 7px #FFFC1D;transform: translateY(2px);}'+
                        // '.bottom-left-d {position:absolute;top: 90%;left: 5%;}'+
                        // '.bottom-right-d {position:absolute;top: 90%;left: 75%;}'+
                        '.okbt {position:absolute;top: -22%;left: 90%;}'+
                        '</style>'+
                        '</div>'+
                        '<style>'+
                        '@media only screen and (max-width: 600px) {p {font-size:3.6vw;color:white;}'+
                        '.f1 {position:absolute;top: 20%;left: -40%;}'+
                        '.f2 {position:absolute;top: 10%;left: 10%;}'+
                        '.f3 {position:absolute;top: 28%;left: 40%;}'+
                        '.p0 {font-size:3.6vw;color:white;}'+
                        '.p1 {font-size:3.6vw;color:white;}'+
                        '.cr {position: relative;text-align: center;color: white;}'+
                        '.btn_1 {width:100%;font-size: 80%;padding:5px;}'+
                        '.bottom-center {position:absolute;top: 115%;left: 32%;}'+
                        '.okbt {position:absolute;top: -30%;left: 110%;}'+
                        '.top-center {position:absolute;top: -30%;left:3%;}'+
                        '.bottom-left {position:absolute;top: 80%;left: -20%;}'+
                        '.ima{width:80%;}'+
                        '.hone{font-size:8vw;color:white;}'+                    
                        '.bottom-right {position:absolute;top: 80%;left: 75%;}}'+
                        '.okbt {text-align: center;cursor: pointer;'+
                        'outline: none;color: #fff;background-color: red;border: none;border-radius: 15px;'+
                        'box-shadow: 0 9px #999;}.okbt:hover {background-color: yellow}.okbt:active {'+
                        'background-color: yellow;box-shadow: 0 5px #666;transform: translateY(4px);}'+
                        '</style>'+
                        '</div>'
                        )
                        const close = document.querySelector(".okbt");
                        const view_rp = document.querySelector(".btn_1");
                        close.addEventListener("click", () => {
                            $('.blockUI.blockOverlay').hide()
                            $('.openerp.oe_blockui_spin_container').hide()
                            self._rpc({
                                model: 'wu.sc.notif',
                                method: 'inactive',
                                args: [[]],
                            });
                        });
                        view_rp.addEventListener("click", () => {
                            $('.blockUI.blockOverlay').hide()
                            $('.openerp.oe_blockui_spin_container').hide()
                            self.do_action({
                            type: 'ir.actions.client',
                            name: 'Target Vs Pencapaian',
                            tag: 'account_report',
                            ignore_session: 'both',
                            context: "{'model':'target.pencapaian.custom'}"
                            });
                            self._rpc({
                                model: 'wu.sc.notif',
                                method: 'inactive',
                                args: [[]],
                            });
                            });
                        }
                    if (data[0]=='-'){
                    }
                // calc_target===============
                });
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
