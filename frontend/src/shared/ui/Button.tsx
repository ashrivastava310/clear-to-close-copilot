import type { ButtonHTMLAttributes } from "react";

import styles from "./ui.module.css";

type Variant = "primary" | "secondary" | "ghost" | "onBrand";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

/** The only button style in the app. Primary is crimson and used once per screen. */
export function Button({
  variant = "secondary",
  className,
  type = "button",
  ...rest
}: ButtonProps) {
  return (
    <button
      type={type}
      className={[styles.button, className].filter(Boolean).join(" ")}
      data-variant={variant}
      {...rest}
    />
  );
}
