import React, { ReactNode } from 'react';

interface CueSectionProps {
  id: string;
  label: string;
  onFocus: () => void;
  children: ReactNode;
}

/**
 * CueSection - Individual Section Wrapper
 * 
 * Wraps each feature section with consistent styling,
 * focus handling, and accessibility attributes.
 * 
 * @param id - Unique identifier for the section
 * @param label - Display label for the section header
 * @param onFocus - Callback when section receives focus
 * @param children - The feature component to render
 */
export const CueSection: React.FC<CueSectionProps> = ({
  id,
  label,
  onFocus,
  children
}) => {
  const handleClick = () => {
    onFocus();
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      onFocus();
    }
  };

  return (
    <section
      className="cue-section"
      id={`section-${id}`}
      data-section-id={id}
      tabIndex={0}
      role="region"
      aria-label={label}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
    >
      <header className="cue-section-header">
        <h2 className="cue-section-title">{label}</h2>
      </header>
      <div className="cue-section-content">
        {children}
      </div>
    </section>
  );
};

export default CueSection;
