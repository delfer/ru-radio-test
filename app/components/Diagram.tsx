'use client';

import { useRef, useState } from 'react';

export function Diagram({ src, alt }: { src: string; alt: string }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const [zoom, setZoom] = useState(false);
  return <>
    <button type="button" className="diagram" aria-label={`Увеличить. ${alt}`}
      onClick={() => dialog.current?.showModal()}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={src.replace(/^\//, './')} alt={alt} />
    </button>
    <dialog ref={dialog} className="viewer" aria-label={alt}
      onClose={() => setZoom(false)} onClick={event => {
        if (event.target === event.currentTarget) dialog.current?.close();
      }}>
      <div>
        <button type="button" onClick={() => dialog.current?.close()}>Закрыть ×</button>
        <button type="button" onClick={() => setZoom(!zoom)}>{zoom ? 'Уместить' : 'Увеличить +'}</button>
      </div>
      <section key={String(zoom)}>
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img className={zoom ? 'zoom' : ''} src={src.replace(/^\//, './')} alt={alt} />
      </section>
    </dialog>
  </>;
}
