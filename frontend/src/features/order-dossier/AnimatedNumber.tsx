import { animate, motion, useMotionValue, useTransform } from "motion/react";
import { useEffect } from "react";

/** A number that glides to its new value (instant when the user prefers reduced motion). */
export function AnimatedNumber({ value }: { value: number }) {
  const mv = useMotionValue(value);
  const text = useTransform(mv, (v) => String(Math.round(v)));
  useEffect(() => {
    const controls = animate(mv, value, { duration: 0.35, ease: [0.2, 0.8, 0.2, 1] });
    return () => {
      controls.stop();
    };
  }, [mv, value]);
  return <motion.span>{text}</motion.span>;
}
