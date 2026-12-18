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
    // La demostración local usa el esquema de la ruta sin depender del servidor de teselas.
    const local = ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname);
    actualizarSinTeselas(local);
    const teselas = tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      opacity: 0,
      referrerPolicy: 'strict-origin-when-cross-origin',
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">colaboradores de OpenStreetMap</a>',
    });
    let espera: number | undefined;
    const usarEsquema = () => {
      window.clearTimeout(espera);
      teselas.remove();
      actualizarSinTeselas(true);
    };
    if (!local) {
      teselas.on('loading', () => {
        teselas.setOpacity(0);
        espera = window.setTimeout(usarEsquema, 5000);
      }).on('load', () => {
        window.clearTimeout(espera);
        teselas.setOpacity(1);
      }).on('tileerror', usarEsquema).addTo(mapa);
    }
    const linea = polyline(puntos, { color: '#007d8b', weight: 5 }).addTo(mapa);
    ruta.nodos.forEach((nodo, indice) => {
      const nombre = document.createElement('span');
      const tipo = indice === 0 ? 'Origen' : indice === puntos.length - 1 ? 'Destino' : 'Enlace';
      nombre.textContent = tipo + ' · ' + nodo.nombre;
      circleMarker(puntos[indice], {
        radius: indice === 0 || indice === puntos.length - 1 ? 8 : 5,
        color: '#004955', fillColor: '#fff', fillOpacity: 1,
      }).bindTooltip(nombre).addTo(mapa);
    });
    mapa.fitBounds(linea.getBounds(), { padding: [28, 28], maxZoom: 15 });
    return () => {
      window.clearTimeout(espera);
      mapa.remove();
    };
  }, [ruta]);

  return <>
    <div ref={contenedor} className="mapa-logistico" aria-label="Mapa de la ruta referencial" />
    {sinTeselas && <p role="status">Vista esquemática local · recorrido referencial sin mapa base.</p>}
  </>;
}
