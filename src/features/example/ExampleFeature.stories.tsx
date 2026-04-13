import type { Meta, StoryObj } from '@storybook/react';
import { ExampleFeature } from './ExampleFeature';

/**
 * ExampleFeature Stories
 * 
 * Demonstrates Story-First development pattern.
 * Create stories BEFORE implementing complex logic.
 */
const meta: Meta<typeof ExampleFeature> = {
  title: 'Features/Example/ExampleFeature',
  component: ExampleFeature,
  parameters: {
    layout: 'centered',
    docs: {
      description: {
        component: 'A sample feature demonstrating the Cue pattern.'
      }
    }
  },
  argTypes: {
    title: {
      control: 'text',
      description: 'The title displayed at the top'
    },
    description: {
      control: 'text',
      description: 'Subtitle/description text'
    }
  },
  tags: ['autodocs']
};

export default meta;
type Story = StoryObj<typeof ExampleFeature>;

/**
 * Default state of the ExampleFeature
 */
export const Default: Story = {
  args: {
    title: 'Welcome to Cue',
    description: 'Cue — AI Operating System for Cursor'
  }
};

/**
 * Custom title example
 */
export const CustomTitle: Story = {
  args: {
    title: 'Your Project Name',
    description: 'Build amazing features with Cue'
  }
};

/**
 * Minimal example
 */
export const Minimal: Story = {
  args: {
    title: 'Cue',
    description: ''
  }
};
