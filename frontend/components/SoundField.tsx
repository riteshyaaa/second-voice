"use client";

import { useEffect, useRef, useState } from "react";
import { soundField } from "@/lib/sound-field";

export default function SoundField() {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [ready, setReady] = useState(false);
  const [reduce, setReduce] = useState(true);

  useEffect(() => {
    const media = matchMedia("(prefers-reduced-motion: reduce)");
    const root = document.documentElement;
    function update() { setReduce(media.matches || root.classList.contains("reduced-motion")); }
    const changes = new MutationObserver(update);
    changes.observe(root, { attributes:true, attributeFilter:["class"] });
    media.addEventListener("change", update);
    update();
    return () => { media.removeEventListener("change", update); changes.disconnect(); };
  }, []);

  useEffect(() => {
    if (!canvas.current || reduce) return;
    const node = canvas.current;
    const renderer = soundField(node);
    if (!renderer) return;
    const field = renderer;
    let frame = 0, last = 0, visible = false, lostContext = false;
    let elapsed = 0, stride = 2, overBudget = 0;
    let x = 0, y = 0, aimX = 0, aimY = 0;
    function point(event: PointerEvent) {
      const box = node.getBoundingClientRect();
      aimX = (event.clientX-box.left)/box.width*2-1;
      aimY = 1-(event.clientY-box.top)/box.height*2;
    }
    function reset() { aimX = aimY = 0; }
    function animate(now: number) {
      frame = requestAnimationFrame(animate);
      if (now-last < 1000/32) return;
      // Thin the mesh on sustained slow frames, keeping the same shape and clock.
      overBudget = now-last > 58 ? overBudget + 2 : Math.max(0, overBudget - 1);
      if (overBudget >= 6 && stride < 8) {
        stride *= 2;
        overBudget = 0;
      }
      elapsed += Math.min(.08,(now-last)/1000);
      last = now;
      x += (aimX-x)*.085;
      y += (aimY-y)*.085;
      field.draw(elapsed,x,y,stride);
    }
    function schedule() {
      cancelAnimationFrame(frame);
      if (visible && !document.hidden && !lostContext) {
        last = performance.now();
        frame = requestAnimationFrame(animate);
      }
    }
    function size() {
      field.resize();
      field.draw(elapsed,x,y,stride);
    }
    const intersection = new IntersectionObserver(([entry]) => {
      visible = entry.isIntersecting;
      schedule();
    });
    const resize = new ResizeObserver(size);
    const lost = () => { lostContext = true; cancelAnimationFrame(frame); setReady(false); };
    intersection.observe(node);
    resize.observe(node);
    node.addEventListener("pointermove", point);
    node.addEventListener("pointerleave", reset);
    node.addEventListener("webglcontextlost",lost);
    document.addEventListener("visibilitychange",schedule);
    setReady(true);
    return () => {
      cancelAnimationFrame(frame);
      intersection.disconnect();
      resize.disconnect();
      node.removeEventListener("pointermove",point);
      node.removeEventListener("pointerleave",reset);
      node.removeEventListener("webglcontextlost",lost);
      document.removeEventListener("visibilitychange",schedule);
      field.dispose();
    };
  }, [reduce]);

  return (
    <div className="sound-field" data-static={!ready || reduce}>
      <canvas ref={canvas} aria-hidden="true" className={ready && !reduce ? "active" : ""} />
    </div>
  );
}
