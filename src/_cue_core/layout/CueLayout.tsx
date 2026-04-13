import React from 'react';
import { APP_CONFIG } from '../../cue.config';
import { useCueState } from '../hooks/useCueState';
import { CueSection } from './CueSection';

/**
 * CueLayout - The Runtime Shell
 * 
 * This is the main layout engine for the Cue system.
 * It renders all registered sections in a configurable order
 * and handles focus/reordering logic.
 * 
 * @remarks
 * DO NOT MODIFY this file unless you understand the Cue system.
 * All features should be registered in cue.config.ts, not here.
 */
export const CueLayout: React.FC = () => {
  const { sections, handleFocus, order } = useCueState(APP_CONFIG.sections);

  return (
    <div className="cue-layout-root" data-layout={APP_CONFIG.layout}>
      {order.map(sectionId => {
        const config = sections.find(s => s.id === sectionId);
        if (!config) return null;

        return (
          <CueSection
            key={sectionId}
            id={sectionId}
            label={config.label}
            onFocus={() => handleFocus(sectionId)}
          >
            <config.component />
          </CueSection>
        );
      })}
    </div>
  );
};

export default CueLayout;
