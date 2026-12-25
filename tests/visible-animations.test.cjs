'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const voice = fs.readFileSync('src/c/main.c', 'utf8');
const controls = fs.readFileSync('src/c/ha_controls.c', 'utf8');

assert.match(voice, /s_app_focused && s_main_visible && s_current_state == UI_STATE_THINKING/);
assert.match(voice, /s_current_state = state;\s*sync_pinwheel\(\);/);
assert.match(voice, /\.appear = main_appear, \.disappear = main_disappear/);
assert.match(voice, /app_focus_service_subscribe\(focus_changed\)/);
assert.match(voice, /controls_set_focus\(focused\)/);
assert.equal(voice.match(/app_timer_register\(100, pinwheel_timer_callback/g).length, 1);

const tick = controls.slice(controls.indexOf('static void fan_tick('), controls.indexOf('static void fan_schedule(void){'));
assert.match(tick, /layer_mark_dirty\(menu_layer_get_layer\(s_menu\)\)/);
assert.doesNotMatch(tick, /menu_layer_reload_data|app_timer_register/);
assert.match(controls, /if\(r->kind==3 && strcmp\(r->state,"on"\)==0\)fan_schedule\(\);/);
assert.equal(controls.match(/fan_schedule\(\);/g).length, 1);
assert.match(controls, /if\(!focused\)fan_stop\(\);/);
assert.match(controls, /static void list_disappear\(Window \*w\)\{fan_stop\(\);\}/);
console.log('Visible-only reply and fan animation checks passed');
