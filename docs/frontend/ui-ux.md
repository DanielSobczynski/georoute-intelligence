# FE-11 — UI/UX and responsive design

## Rationale

User feedback and local screenshots showed a long left panel and a basemap warning that could remain visible even after tiles were displayed. Keep the two existing workspaces and compact layout instead of introducing a framework or restructuring the analytical engine.

## Changes

- Desktop: sticky top bar; independently scrolling sidebar with an action panel outside the scroll region. Default map height uses a smaller viewport proportion to leave room for results. Expand map provides an alternate larger view.
- Narrow screens: controls and map/results stack in document order; sticky Controls / Map / Results links provide direct navigation. Result cards reflow and the ranking table scrolls horizontally within its own keyboard-focusable region.
- Add a collapsed coordinate entry form for keyboard-based placement. The existing study area validation and candidate limit apply; route placement uses the selected endpoint. The backend still validates network snapping.
- Add mode-specific legend hints and busy state semantics. Existing candidate colours and selection behaviour remain unchanged.
- Separate tile load notices from API and analytical errors. A tile error marks the current Leaflet loading cycle; the completed cycle reports a partial-failure notice. A successful subsequent cycle or removal of the basemap clears it. No retry timer or external provider is introduced. Leaflet initialisation failures remain real application messages.
- A ResizeObserver updates Leaflet when the map viewport changes.

## Acceptance criteria

Desktop sidebar action remains reachable without scrolling the entire page; mobile controls and map can be reached with shortcuts; coordinate entry validates study area and mode; ranking stays within its scroll container; tile notices never overwrite API errors. Validate in a real browser with the local backend and CDN access. This is a pragmatic accessibility improvement, not a formal WCAG conformance claim.
