import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createTileStatus,TILE_WARNING} from '../js/tile-status.js';
test('successful tile cycle clears previous partial failure',()=>{const notices=[];const s=createTileStatus(v=>notices.push(v));s.start();s.error();s.finish();s.start();s.finish();assert.deepEqual(notices,[TILE_WARNING,'']);});
test('multiple errors emit one notice only on completion',()=>{const notices=[];const s=createTileStatus(v=>notices.push(v));s.start();s.error();s.error();assert.deepEqual(notices,[]);s.finish();assert.deepEqual(notices,[TILE_WARNING]);});
test('switching off basemap clears notice and ignores late events',()=>{const notices=[];const s=createTileStatus(v=>notices.push(v));s.start();s.error();s.finish();s.hide();s.error();s.finish();assert.deepEqual(notices,[TILE_WARNING,'']);s.start();s.finish();assert.deepEqual(notices,[TILE_WARNING,'','']);});
