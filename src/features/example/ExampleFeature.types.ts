/**
 * Type definitions for ExampleFeature
 * 
 * Keep type files under 50 lines per project-profile.md
 */

export interface ExampleFeatureProps {
  /** The title displayed at the top */
  title?: string;
  /** Subtitle/description text */
  description?: string;
}

export interface ExampleFeatureState {
  /** Whether the instructions are expanded */
  instructionsExpanded: boolean;
  /** Whether the resources are expanded */
  resourcesExpanded: boolean;
}
