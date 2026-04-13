import React, { ReactNode, useState } from 'react';

/**
 * Props for empty state display
 */
export interface EmptyStateProps {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: {
    label: string;
    onClick: () => void;
  };
  helpLink?: {
    label: string;
    url: string;
  };
}

/**
 * Props for help panel
 */
export interface HelpPanelProps {
  title: string;
  description: string;
  requirements?: string[];
  nextSteps?: string[];
  links?: Array<{ label: string; url: string }>;
}

/**
 * CueModule Props
 */
interface CueModuleProps {
  id: string;
  label: string;
  children: ReactNode;
  helpContent?: HelpPanelProps;
  emptyState?: EmptyStateProps;
  isEmpty?: boolean;
  isCollapsed?: boolean;
  onToggle?: () => void;
  onFocus?: () => void;
  className?: string;
}

/**
 * CueModule Component
 * 
 * A self-contained module following the Portal interaction model.
 * Includes built-in support for:
 * - Help panels
 * - Empty states
 * - Collapse/expand
 * - Focus handling
 */
export const CueModule: React.FC<CueModuleProps> = ({
  id,
  label,
  children,
  helpContent,
  emptyState,
  isEmpty = false,
  isCollapsed = false,
  onToggle,
  onFocus,
  className = '',
}) => {
  const [showHelp, setShowHelp] = useState(false);

  const handleHeaderClick = () => {
    onToggle?.();
    if (isCollapsed) {
      onFocus?.();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      handleHeaderClick();
    }
  };

  return (
    <section
      className={`cue-module ${className}`}
      id={`module-${id}`}
      data-module-id={id}
      data-collapsed={isCollapsed}
    >
      {/* Header */}
      <header
        className="cue-module-header"
        onClick={handleHeaderClick}
        onKeyDown={handleKeyDown}
        tabIndex={0}
        role="button"
        aria-expanded={!isCollapsed}
        aria-controls={`module-content-${id}`}
      >
        <div className="cue-module-header-left">
          <span className="cue-module-expand-icon">
            {isCollapsed ? '▶' : '▼'}
          </span>
          <h2 className="cue-module-title">{label}</h2>
        </div>
        
        <div className="cue-module-header-right">
          {helpContent && (
            <button
              className="cue-module-help-toggle"
              onClick={(e) => {
                e.stopPropagation();
                setShowHelp(!showHelp);
              }}
              aria-label="Toggle help"
            >
              ?
            </button>
          )}
        </div>
      </header>

      {/* Help Panel */}
      {helpContent && showHelp && (
        <div className="cue-module-help-panel">
          <div className="cue-module-help-header">
            <span>📘 {helpContent.title}</span>
            <button onClick={() => setShowHelp(false)}>×</button>
          </div>
          <p>{helpContent.description}</p>
          
          {helpContent.requirements && (
            <div>
              <strong>What you'll need:</strong>
              <ul>
                {helpContent.requirements.map((req, i) => (
                  <li key={i}>{req}</li>
                ))}
              </ul>
            </div>
          )}
          
          {helpContent.nextSteps && (
            <div>
              <strong>What happens next:</strong>
              <ul>
                {helpContent.nextSteps.map((step, i) => (
                  <li key={i}>{step}</li>
                ))}
              </ul>
            </div>
          )}
          
          {helpContent.links && (
            <div className="cue-module-help-links">
              {helpContent.links.map((link, i) => (
                <a key={i} href={link.url}>{link.label}</a>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Content */}
      {!isCollapsed && (
        <div
          id={`module-content-${id}`}
          className="cue-module-content"
        >
          {isEmpty && emptyState ? (
            <EmptyState {...emptyState} />
          ) : (
            children
          )}
        </div>
      )}
    </section>
  );
};

/**
 * Empty State Component
 */
const EmptyState: React.FC<EmptyStateProps> = ({
  icon,
  title,
  description,
  action,
  helpLink,
}) => (
  <div className="cue-empty-state">
    {icon && <div className="cue-empty-state-icon">{icon}</div>}
    <h3 className="cue-empty-state-title">{title}</h3>
    <p className="cue-empty-state-description">{description}</p>
    {action && (
      <button
        className="cue-empty-state-action"
        onClick={action.onClick}
      >
        {action.label}
      </button>
    )}
    {helpLink && (
      <a
        className="cue-empty-state-help"
        href={helpLink.url}
      >
        {helpLink.label}
      </a>
    )}
  </div>
);

export default CueModule;
