import {createTileStatus} from './tile-status.js';
// Leaflet uses [latitude, longitude] for its map methods; GeoJSON uses [longitude, latitude].
export function initializeMap(container, onCoordinates, onTileStatus) {
  if (!globalThis.L) throw new Error('Leaflet could not load. Check the internet connection or CDN access.');
  const L = globalThis.L;
  const map = L.map(container, {minZoom: 5, maxZoom: 19}).setView([50.0647, 19.9450], 11);
  const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a>',
  });
  const tileStatus = createTileStatus(onTileStatus);
  tiles.on('loading', tileStatus.start);
  tiles.on('tileerror', tileStatus.error);
  tiles.on('load', tileStatus.finish);
  tiles.on('remove', tileStatus.hide);
  tiles.addTo(map);
  // CSS layout changes (mobile/desktop or map height toggle) must update Leaflet's viewport.
  if (typeof ResizeObserver !== 'undefined') {
    const observer = new ResizeObserver(() => map.invalidateSize({pan:false, debounceMoveend:true}));
    observer.observe(container);
    map.once('unload', () => observer.disconnect());
  }
  const boundary = L.geoJSON(null, {style: {color: '#206879', weight: 2, dashArray: '6 5', fillColor: '#438e93', fillOpacity: 0.07, interactive: false}}).addTo(map);
  const markers = L.layerGroup().addTo(map);
  const markerById = new Map();
  map.createPane('catchments'); map.getPane('catchments').style.zIndex=350;
  map.createPane('snapOffsets'); map.getPane('snapOffsets').style.zIndex=450;
  const catchments=L.layerGroup().addTo(map), snaps=L.layerGroup().addTo(map);
  const resultLayers=new Map();
  const routeEndpoints=L.layerGroup(), routeLayer=L.layerGroup(), routeSnaps=L.layerGroup();
  const basemaps={'OpenStreetMap':tiles,'No basemap':L.layerGroup()};
  const assessmentOverlays={'Candidates':markers,'Accessibility areas':catchments,'Snapping offsets':snaps};
  const routeOverlays={'Route endpoints':routeEndpoints,'Route':routeLayer,'Route snapping offsets':routeSnaps};
  let layerControl=L.control.layers(basemaps,{'Study area':boundary,...assessmentOverlays},{position:'topright'}).addTo(map);
  L.control.scale({imperial: false}).addTo(map);
  map.on('click', event => onCoordinates(event.latlng.lng, event.latlng.lat));
  function fitStudyArea() {
    const bounds = boundary.getBounds();
    if (bounds.isValid()) map.fitBounds(bounds, {padding: [24, 24], maxZoom: 15});
  }
  function setStudyArea(geometry) {
    if (!geometry || !['Polygon', 'MultiPolygon'].includes(geometry.type)) throw new Error('Study area has an unsupported geometry.');
    // Build before replacing the current boundary.
    const candidate = L.geoJSON(geometry);
    if (!candidate.getBounds().isValid()) throw new Error('Study area is empty or invalid.');
    boundary.clearLayers(); boundary.addData(geometry); fitStudyArea();
  }
  function clearStudyArea() { boundary.clearLayers(); }
  function syncCandidates(candidates, colors, onMove, locked) {
    for (const [id, marker] of markerById) {
      if (!candidates.some(c => c.id === id)) { markers.removeLayer(marker); markerById.delete(id); }
    }
    for (const candidate of candidates) {
      const [lon,lat] = candidate.coordinates;
      let marker = markerById.get(candidate.id);
      if (!marker) {
        // IDs and colors are generated locally from a fixed palette, not user HTML.
        const icon = L.divIcon({className:'candidate-marker',html:`<span class="candidate-pin" style="background:${colors[candidate.id]}">${candidate.id}</span>`,iconSize:[32,32],iconAnchor:[16,16]});
        marker=L.marker([lat,lon],{icon,draggable:true,bubblingMouseEvents:false,keyboard:true,title:`Candidate ${candidate.id}`}).addTo(markers);
        marker.on('dragend', () => { const p=marker.getLatLng(); onMove(candidate.id,[p.lng,p.lat]); });
        markerById.set(candidate.id,marker);
      }
      marker.setLatLng([lat,lon]);
      const label=document.createElement('span'); label.textContent=candidate.name;
      if (marker.getTooltip()) marker.setTooltipContent(label); else marker.bindTooltip(label,{direction:'top',offset:[0,-15]});
      if (locked) marker.dragging?.disable(); else marker.dragging?.enable();
    }
  }
  function setAddMode(active) { container.classList.toggle('adding-points',active); }
  function clearResults() { catchments.clearLayers(); snaps.clearLayers(); resultLayers.clear(); }
  function showResults(rows, colors, onSelect) {
    clearResults();
    for (const r of rows) {
      const id=r.candidate.id, color=colors[id];
      const label=document.createElement('span'); label.textContent=`${id} — ${r.candidate.name}`;
      const area=L.geoJSON(r.accessibility_geometry,{pane:'catchments',bubblingMouseEvents:false,
        style:{color,weight:2,fillColor:color,fillOpacity:.16,bubblingMouseEvents:false},
        pointToLayer:(_,latlng)=>L.circleMarker(latlng,{pane:'catchments',radius:8,color,fillOpacity:.3,bubblingMouseEvents:false})}).addTo(catchments);
      area.bindTooltip(label); area.on('click',()=>onSelect(id,false));
      const [x,y]=r.candidate.coordinates, [sx,sy]=r.snapped_coordinates;
      const line=L.polyline([[y,x],[sy,sx]],{pane:'snapOffsets',color,weight:2,dashArray:'4 4',interactive:false}).addTo(snaps);
      const dot=L.circleMarker([sy,sx],{pane:'snapOffsets',radius:5,color,fillColor:'#fff',fillOpacity:1,weight:2,bubblingMouseEvents:false}).addTo(snaps);
      dot.bindTooltip(`Snap ${id}: ${r.snap_distance_m.toFixed(1)} m`); dot.on('click',()=>onSelect(id,false));
      resultLayers.set(id,{area,line,dot,color});
    }
  }
  function selectResult(id, zoom=false) {
    for(const [key,r] of resultLayers){ const active=id===null || key===id;
      r.area.setStyle({weight:key===id?4:active?2:1,opacity:active?1:.3,fillOpacity:key===id?.27:active?.16:.035});
      r.line.setStyle({opacity:active?1:.25});r.dot.setStyle({opacity:active?1:.25,fillOpacity:active?1:.25});
      if(key===id){r.area.eachLayer(layer=>layer.bringToFront?.());if(zoom){const b=r.area.getBounds();b.extend(r.line.getBounds());if(b.isValid())map.fitBounds(b,{padding:[28,28],maxZoom:16});}}
    }
  }
  function fitResults(){const b=L.latLngBounds([]);for(const r of resultLayers.values()){b.extend(r.area.getBounds());b.extend(r.line.getBounds());}if(b.isValid())map.fitBounds(b,{padding:[28,28],maxZoom:16});}
  function setWorkspace(mode){
    for(const layer of [markers,catchments,snaps]) mode==='assessment'?map.addLayer(layer):map.removeLayer(layer);
    for(const layer of [routeEndpoints,routeLayer,routeSnaps]) mode==='routing'?map.addLayer(layer):map.removeLayer(layer);
    layerControl.remove();layerControl=L.control.layers(basemaps,{'Study area':boundary,...(mode==='assessment'?assessmentOverlays:routeOverlays)},{position:'topright'}).addTo(map);
  }
  function syncRouteEndpoints(points){
    routeEndpoints.clearLayers();
    for(const [key,c] of Object.entries(points)){
      if(!c)continue;
      const color=key==='origin'?'#176b78':'#b94d61', letter=key==='origin'?'O':'D';
      const icon=L.divIcon({className:'candidate-marker',html:`<span class="candidate-pin" style="background:${color}">${letter}</span>`,iconSize:[32,32],iconAnchor:[16,16]});
      L.marker([c[1],c[0]],{icon,bubblingMouseEvents:false,title:key}).bindTooltip(key==='origin'?'Origin':'Destination').addTo(routeEndpoints);
    }
  }
  function clearRoute(){routeLayer.clearLayers();routeSnaps.clearLayers();}
  function showRoute(result,points){
    clearRoute();
    L.geoJSON(result.geometry,{style:{color:'#673ab7',weight:5,opacity:.9},pointToLayer:(_,p)=>L.circleMarker(p,{radius:8,color:'#673ab7',fillOpacity:.6})}).addTo(routeLayer);
    for(const [key,c] of Object.entries(points)){
      const snapped=result[`snapped_${key}`],color=key==='origin'?'#176b78':'#b94d61';
      L.polyline([[c[1],c[0]],[snapped[1],snapped[0]]],{color,weight:2,dashArray:'4 4',interactive:false}).addTo(routeSnaps);
      L.circleMarker([snapped[1],snapped[0]],{radius:5,color,fillColor:'#fff',fillOpacity:1,weight:2}).addTo(routeSnaps);
    }
  }
  function fitRoute(){const b=L.latLngBounds([]);for(const group of [routeLayer,routeSnaps,routeEndpoints])group.eachLayer(l=>{if(l.getBounds)b.extend(l.getBounds());else if(l.getLatLng)b.extend(l.getLatLng());});if(b.isValid())map.fitBounds(b,{padding:[28,28],maxZoom:16});}
  return {setWorkspace,syncRouteEndpoints,clearRoute,showRoute,fitRoute,map, setStudyArea, fitStudyArea, clearStudyArea, syncCandidates, setAddMode, clearResults, showResults, selectResult, fitResults};
}
