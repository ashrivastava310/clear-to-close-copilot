import { type ButtonHTMLAttributes, forwardRef } from "react";

import styles from "./ui.module.css";

type Variant = "primary" | "secondary" | "ghost" | "onBrand";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
}

/**
 * The only button style in the app. Primary is crimson and used once per screen.
 * Forwards its ref so Radix triggers (`asChild`) can focus it and return focus to it.
 */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(function Button(
  { variant = "secondary", className, type = "button", ...rest },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type}
      className={[styles.button, className].filter(Boolean).join(" ")}
      data-variant={variant}
      {...rest}
    />
  );
});
