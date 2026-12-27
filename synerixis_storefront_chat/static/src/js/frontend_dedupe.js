/**
 * Runs right after the module's chat widget, before the deferred chat script.
 * If the page already contains a chat widget that this module did not add
 * (for example a snippet pasted into the website), remove the module's widget
 * and its stylesheet and chat script tag, so the page keeps one chat button.
 */
(function () {
    'use strict';

    var ROOT_SEL = '.synerixis-chat-root, [data-synerixis-chat], #synerixis-chat-root';
    var moduleRoots = document.querySelectorAll('[data-synerixis-odoo-module="1"]');
    if (!moduleRoots.length) { return; }

    var all = document.querySelectorAll(ROOT_SEL);
    var external = false;
    for (var i = 0; i < all.length; i++) {
        if ('1' !== all[i].getAttribute('data-synerixis-odoo-module')) {
            external = true;
            break;
        }
    }
    if (!external) { return; }

    for (var j = 0; j < moduleRoots.length; j++) {
        if (moduleRoots[j].parentNode) { moduleRoots[j].parentNode.removeChild(moduleRoots[j]); }
    }

    var assets = [
        document.getElementById('synerixis-storefront-chat-css'),
        document.getElementById('synerixis-storefront-chat-js')
    ];
    for (var k = 0; k < assets.length; k++) {
        if (assets[k] && assets[k].parentNode) { assets[k].parentNode.removeChild(assets[k]); }
    }
})();
