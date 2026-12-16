// A tile failure is not an API failure. Publish one notice per completed load cycle.
export const TILE_WARNING = 'Some basemap tiles could not load. Analytical layers remain available. Pan or zoom to retry.';
export function createTileStatus(notify) {
  let active = true;
  let failed = false;
  return {
    start() { active = true; failed = false; },
    error() { if (active) failed = true; },
    finish() { if (active) notify(failed ? TILE_WARNING : ''); },
    hide() { active = false; failed = false; notify(''); },
  };
}
