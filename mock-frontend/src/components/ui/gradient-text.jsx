/**
 * GradientText — Animated Coffee × Beige Gradient Text Effect
 *
 * Pure CSS implementation of the animated gradient text effect.
 * Uses mix-blend-mode: lighten with animated gradient blobs to create
 * a warm, sophisticated text gradient that shifts organically.
 *
 * Usage:
 *   <GradientText>works with you</GradientText>
 *   <GradientText as="h2" className="my-class">Premium AI</GradientText>
 */
export function GradientText({ children, as: Component = 'span', className = '', style = {}, ...props }) {
  return (
    <Component
      className={`gradient-text-wrapper ${className}`}
      style={style}
      {...props}
    >
      {children}

      <span className="gradient-text-blend-layer">
        <span className="gradient-text-blob gradient-text-blob--1" />
        <span className="gradient-text-blob gradient-text-blob--2" />
        <span className="gradient-text-blob gradient-text-blob--3" />
        <span className="gradient-text-blob gradient-text-blob--4" />
      </span>
    </Component>
  );
}

export default GradientText;
