// core/app-version.js — single source of truth for user-visible extension version
(function (global) {
  'use strict';
  global.GPD_APP_VERSION = '7.5.1';
})(typeof globalThis !== 'undefined' ? globalThis : typeof window !== 'undefined' ? window : self);
