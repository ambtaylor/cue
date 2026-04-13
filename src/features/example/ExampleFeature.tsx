import React from 'react';

interface ExampleFeatureProps {
  title?: string;
  description?: string;
}

/**
 * ExampleFeature - Getting Started Component
 * 
 * This is a sample feature demonstrating the Cue pattern.
 * Replace this with your own features.
 * 
 * @example
 * // Register in cue.config.ts:
 * {
 *   id: 'example',
 *   label: 'Getting Started',
 *   component: ExampleFeature
 * }
 */
export const ExampleFeature: React.FC<ExampleFeatureProps> = ({
  title = 'Welcome to Cue',
  description = 'Cue — AI Operating System for Cursor'
}) => {
  return (
    <div className="example-feature">
      <h3>{title}</h3>
      <p>{description}</p>
      
      <div className="example-feature__instructions">
        <h4>Quick Start</h4>
        <ol>
          <li>
            <strong>Create a plan:</strong> Say "Start implementing [feature-name]"
          </li>
          <li>
            <strong>Review the spec:</strong> Check docs/plans/active/
          </li>
          <li>
            <strong>Build your feature:</strong> The Code Agent will guide you
          </li>
          <li>
            <strong>Pass review:</strong> The Review Agent checks quality
          </li>
        </ol>
      </div>

      <div className="example-feature__links">
        <h4>Resources</h4>
        <ul>
          <li>📖 docs/_ai_system/README.md - System Manifesto</li>
          <li>🔧 docs/_ai_system/standards/project-profile.md - Tech Stack</li>
          <li>📋 docs/_ai_system/templates/plan-template.md - Plan Template</li>
        </ul>
      </div>
    </div>
  );
};

export default ExampleFeature;
