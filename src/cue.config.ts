// CUE USER REGISTRY FILE
// Import your features here and register them in APP_CONFIG

import { ExampleFeature } from './features/example/ExampleFeature';

export interface SectionConfig {
  id: string;
  label: string;
  component: React.ComponentType;
}

export interface CueConfig {
  layout: 'magnetic' | 'grid' | 'tabs';
  sections: SectionConfig[];
}

export const APP_CONFIG: CueConfig = {
  layout: 'magnetic', // or 'grid', 'tabs'
  sections: [
    {
      id: 'example',
      label: 'Getting Started',
      component: ExampleFeature
    }
    // Add your features here:
    // {
    //   id: 'your-feature',
    //   label: 'Your Feature Label',
    //   component: YourFeatureComponent
    // }
  ]
};
