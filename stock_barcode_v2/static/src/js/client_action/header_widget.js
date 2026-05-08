// odoo.define('stock_barcode_v2.HeaderWidget', function (require) {
// 'use strict';

// var Widget = require('web.Widget');

// var HeaderWidget = Widget.extend({
//     'template': 'stock_barcode_header_widget',
//     events: {
//         'click .o_exit': '_onClickExit',
//         'click .o_show_information': '_onClickShowInformation',
//         'click .o_show_settings': '_onClickShowSettings',
//         'click .o_close': '_onClickClose',
//     },

//     init: function (parent) {
//         this._super.apply(this, arguments);
//         this.title = parent.title;
//     },

//     //--------------------------------------------------------------------------
//     // Public
//     //--------------------------------------------------------------------------

//     /**
//      * Toggle the header between two display modes: `init` and `specialized`.
//      * - in init mode: exit, informations and settings button are displayed;
//      * - in settings mode: close button is displayed.
//      *
//      * @param {string} mode: "init" or "settings".
//      */
//     toggleDisplayContext: function (mode) {
//         var $showInformation = this.$('.o_show_information');
//         var $showSettings = this.$('.o_show_settings');
//         var $close = this.$('.o_close');
//         var $exit = this.$('.o_exit');

//         if (mode === 'init') {
//             $showInformation.toggleClass('o_hidden', false);
//             $showSettings.toggleClass('o_hidden', false);
//             $close.toggleClass('o_hidden', true);
//             $exit.toggleClass('o_invisible', false);
//         } else if (mode === 'specialized') {
//             $showInformation.toggleClass('o_hidden', true);
//             $showSettings.toggleClass('o_hidden', true);
//             $close.toggleClass('o_hidden', false);
//             $exit.toggleClass('o_invisible', true);
//         }
//     },

//     //--------------------------------------------------------------------------
//     // Handlers
//     //--------------------------------------------------------------------------

//     /**
//      * Handles the click on the `exit button`.
//      *
//      * @private
//      * @param {MouseEvent} ev
//      */
//     _onClickExit: function (ev) {
//         ev.stopPropagation();
//         this.trigger_up('history_back');
//         this.trigger_up('reload');
//     },

//     /**
//      * Handles the click on the `settings button`.
//      *
//      * @private
//      * @param {MouseEvent} ev
//      */
//      _onClickShowInformation: function (ev) {
//         ev.stopPropagation();
//         this.trigger_up('show_information');
//     },

//     /**
//      * Handles the click on the `settings button`.
//      *
//      * @private
//      * @param {MouseEvent} ev
//      */
//      _onClickShowSettings: function (ev) {
//         ev.stopPropagation();
//         this.trigger_up('show_settings');
//     },

//     /**
//      * Handles the click on the `close button`.
//      *
//      * @private
//      * @param {MouseEvent} ev
//      */
//      _onClickClose: function (ev) {
//         ev.stopPropagation();
//         this.trigger_up('reload');
//     },
// });

// return HeaderWidget;

// });
odoo.define("stock_barcode_v2.HeaderWidget", function (require) {
  "use strict";

  var Widget = require("web.Widget");
  var core = require("web.core");

  var HeaderWidget = Widget.extend({
    template: "stock_barcode_header_widget",
    events: {
      "click .o_exit": "_onClickExit",
      "click .o_show_information": "_onClickShowInformation",
      "click .o_show_settings": "_onClickShowSettings",
      "click .o_close": "_onClickClose",
      "click .o_open_camera": "_onClickOpenCamera",
    },

    init: function (parent) {
      this._super.apply(this, arguments);
      this.title = parent.title;
      this.scanner = null;
      this.manualClose = false; // 🔑 penentu stop manual / auto

      if (!$('script[src*="html5-qrcode"]').length) {
        $("head").append(
          '<script src="https://unpkg.com/html5-qrcode"></script>',
        );
      }
    },

    start: function () {
      var self = this;
      return this._super.apply(this, arguments).then(function () {
        var $camBtn = $("<button/>", {
          class: "btn btn-secondary o_open_camera ml-2",
          html: '<i class="fa fa-camera"/>',
          style: "padding: 5px 15px; margin-left: 10px; border-radius: 4px;",
        });
        self.$(".o_show_information").after($camBtn);

        if (!$("#camera_wrapper").length) {
          // Tambahkan CSS Khusus untuk menangani tampilan Desktop vs Mobile
          $("head").append(`
            <style>
              #camera_wrapper {
                display:none; position:fixed; top:0; left:0; width:100%; height:100%; 
                background:rgba(0,0,0,0.9); z-index:999999;
                display: flex; flex-direction: column; align-items: center; justify-content: center;
              }
              /* Kontainer Kamera */
              .scanner-container {
                width: 100%; 
                max-width: 500px; /* Batas lebar di Web Desktop */
                background: #000;
                position: relative;
              }
              /* Responsif: Jika di Mobile (layar kecil), lebarnya 100% */
              @media (max-width: 767px) {
                .scanner-container {
                  max-width: 100%;
                  height: 100%;
                }
              }
            </style>
          `);

          // Gunakan struktur pembungkus .scanner-container
          $("body").append(`
                <div id="camera_wrapper" style="display:none;">
                    <div class="scanner-container">
                        <div id="reader"></div>
                        <div style="text-align:center; padding: 20px; position: absolute; bottom: 0; width: 100%;">
                            <button id="close_scanner" class="btn btn-danger btn-lg" style="border-radius:50px; width:70px; height:70px;">
                                <i class="fa fa-times fa-2x"></i>
                            </button>
                        </div>
                    </div>
                </div>
            `);

          $(document).on("click", "#close_scanner", function () {
            self.manualClose = true; // ❌ stop manual
            self._stopScanner();
          });
        }
      });
    },

    _onClickOpenCamera: function (ev) {
      ev.stopPropagation();
      var self = this;

      self.manualClose = false; // 🔄 reset
      $("#camera_wrapper").css("display", "flex"); // Gunakan flex agar centering jalan

      this.scanner = new Html5Qrcode("reader");

      // Pengaturan Config yang lebih stabil
      const config = {
        fps: 20,
        qrbox: function (viewfinderWidth, viewfinderHeight) {
          let minEdge = Math.min(viewfinderWidth, viewfinderHeight);
          let fontSize = Math.floor(minEdge * 0.6);
          return { width: fontSize, height: fontSize };
        },
        aspectRatio: 1.0,
      };

      this.scanner
        .start({ facingMode: "environment" }, config, (decodedText) => {
          if (navigator.vibrate) navigator.vibrate(150);
          core.bus.trigger("barcode_scanned", decodedText);
          self._stopScanner();
        })
        .catch((err) => {
          console.error("Kamera gagal dibuka: ", err);
          alert("Gagal membuka kamera. Pastikan menggunakan HTTPS.");
          $("#camera_wrapper").hide();
        });
    },

    _stopScanner: function () {
      var self = this;

      if (this.scanner) {
        this.scanner
          .stop()
          .then(function () {
            self.scanner = null;
            $("#camera_wrapper").hide();

            // 🔁 Jika bukan close manual → buka lagi kamera
            if (!self.manualClose) {
              setTimeout(() => {
                self._onClickOpenCamera(new Event("auto"));
              }, 500); // jeda biar UI halus
            }
          })
          .catch(function () {
            $("#camera_wrapper").hide();
          });
      } else {
        $("#camera_wrapper").hide();
      }
    },

    // Fungsi lain tetap sama
    toggleDisplayContext: function (mode) {
      var $showInformation = this.$(".o_show_information");
      var $showSettings = this.$(".o_show_settings");
      var $close = this.$(".o_close");
      var $exit = this.$(".o_exit");
      var $camera = this.$(".o_open_camera");

      if (mode === "init") {
        $showInformation.toggleClass("o_hidden", false);
        $showSettings.toggleClass("o_hidden", false);
        $camera.toggleClass("o_hidden", false);
        $close.toggleClass("o_hidden", true);
        $exit.toggleClass("o_invisible", false);
      } else if (mode === "specialized") {
        $showInformation.toggleClass("o_hidden", true);
        $showSettings.toggleClass("o_hidden", true);
        $camera.toggleClass("o_hidden", true);
        $close.toggleClass("o_hidden", false);
        $exit.toggleClass("o_invisible", true);
      }
    },

    _onClickExit: function (ev) {
      ev.stopPropagation();
      this.trigger_up("history_back");
      this.trigger_up("reload");
    },
    _onClickShowInformation: function (ev) {
      ev.stopPropagation();
      this.trigger_up("show_information");
    },
    _onClickShowSettings: function (ev) {
      ev.stopPropagation();
      this.trigger_up("show_settings");
    },
    _onClickClose: function (ev) {
      ev.stopPropagation();
      this.trigger_up("reload");
    },
  });

  return HeaderWidget;
});
