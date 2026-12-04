import { useEffect, useRef, useState } from 'react';
import { circleMarker, map, polyline, tileLayer } from 'leaflet';
import type { LatLngTuple } from 'leaflet';
import type { RutaDistribucion } from '../../lib/api/logistica';
import 'leaflet/dist/leaflet.css';

export function MapaRuta({ ruta }: { ruta: RutaDistribucion }) {
  const contenedor = useRef<HTMLDivElement>(null);
  const [sinTeselas, actualizarSinTeselas] = useState(false);

  useEffect(() => {
    if (!contenedor.current || !ruta.nodos.length) return;
    const puntos: LatLngTuple[] = ruta.nodos.map(n => [Number(n.latitud), Number(n.longitud)]);
    const mapa = map(contenedor.current, { scrollWheelZoom: false });
    actualizarSinTeselas(false);
    const teselas = tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    });
    teselas.on('tileerror', () => actualizarSinTeselas(true)).addTo(mapa);
    const linea = polyline(puntos, { color: '#007d8b', weight: 5 }).addTo(mapa);
    ruta.nodos.forEach((nodo, indice) => {
      const nombre = document.createElement('span');
      nombre.textContent = nodo.nombre;
      circleMarker(puntos[indice], {
        radius: indice === 0 || indice === puntos.length - 1 ? 8 : 5,
        color: '#004955', fillColor: '#fff', fillOpacity: 1,
      }).bindTooltip(nombre).addTo(mapa);
    });
    mapa.fitBounds(linea.getBounds(), { padding: [28, 28], maxZoom: 15 });
    return () => { mapa.remove(); };
  }, [ruta]);

  return <>
    <div ref={contenedor} className="mapa-logistico" aria-label="Mapa de la ruta referencial" />
    {sinTeselas && <p role="status">El mapa base no está disponible. Puedes consultar el recorrido en la lista.</p>}
  </>;
}
