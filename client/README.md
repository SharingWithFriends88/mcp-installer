# CE Triage Navigator - Interactive Flowchart

An interactive flowchart visualization tool for the CE Triage Navigator Pro V003, built with React, TypeScript, and Tailwind CSS.

## Features

- 📊 Interactive flowchart visualization with pan and zoom
- 🎨 Color-coded nodes by type (Start, Decision, Action, End)
- 🔍 Real-time search across all node content
- 📍 Path tracking to monitor navigation through the flowchart
- 📱 Responsive design with detailed node information panels
- 🎯 Visual highlighting of current position and search results

## Getting Started

### Prerequisites

- Node.js 18 or higher
- npm or yarn

### Installation

```bash
cd client
npm install
```

### Development

Start the development server:

```bash
npm run dev
```

The application will be available at `http://localhost:3000`

### Building for Production

```bash
npm run build
```

The built files will be in the `dist/` directory.

### Preview Production Build

```bash
npm run preview
```

## Technology Stack

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Vite** - Build tool and dev server
- **Tailwind CSS** - Styling
- **Lucide React** - Icons
- **Shadcn UI** - UI component library

## Project Structure

```
client/
├── src/
│   ├── components/
│   │   ├── InteractiveFlowchart.tsx   # Main flowchart component
│   │   └── ui/                         # Shadcn UI components
│   ├── lib/
│   │   ├── utils.ts                   # Utility functions
│   │   ├── trpc.ts                    # Mock tRPC client
│   │   └── mockData.ts                # Sample flowchart data
│   ├── App.tsx                        # Root component
│   ├── main.tsx                       # Entry point
│   └── index.css                      # Global styles
├── public/                            # Static assets
├── index.html                         # HTML template
└── package.json
```

## Data Structure

The flowchart uses the following node structure:

- **Start Nodes** (Green): Entry points for the flowchart
- **Decision Nodes** (Purple): Branching points based on conditions
- **Action Nodes** (Blue): Steps to be performed
- **End Nodes** (Red): Terminal points in the flow

Each node contains:
- Title and description
- Agent scripts for customer service representatives
- Decision triggers (for decision nodes)
- Links to next steps in the flow
- Position information for visual layout

## Development Notes

This is currently using mock data defined in `src/lib/mockData.ts`. In a production environment, you would:

1. Set up a real backend server with tRPC
2. Connect to a database
3. Implement authentication and authorization
4. Add CRUD operations for flowchart management

## License

MIT
