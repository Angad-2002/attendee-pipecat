# Pipecat Voice Agent

A modern voice agent implementation using Pipecat framework with:
- **Sarvam AI TTS** for high-quality Indian language text-to-speech
- **Groq STT** for fast and accurate speech-to-text using Whisper
- **Groq LLM** for intelligent conversation processing
- **Attendee Integration** for seamless meeting participation

## Features

- 🎙️ Real-time speech-to-text using Groq's Whisper API
- 🗣️ Natural text-to-speech with Sarvam AI voices
- 🧠 Intelligent conversation handling with Groq LLMs
- 💾 Context-aware conversations with memory
- 🎯 Meeting integration via Attendee platform
- ⚡ Low-latency WebSocket communication

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Environment Configuration

Copy `env_example.txt` to `.env` and add your API keys:

```bash
cp env_example.txt .env
```

Edit `.env` with your actual API keys:
- `GROQ_API_KEY`: Get from [Groq Console](https://console.groq.com/)
- `SARVAM_API_KEY`: Get from [Sarvam AI](https://www.sarvam.ai/)
- `ATTENDEE_API_KEY`: Get from [Attendee Labs](https://attendee.dev/)

### 3. Run the Application

```bash
python main.py
```

The server will start on `http://localhost:8000`

## API Configuration

### Groq Configuration
- **STT Model**: `whisper-large-v3` for high accuracy speech recognition
- **LLM Model**: `llama-3.3-70b-versatile` for intelligent conversation
- **Streaming**: Enabled for real-time responses

### Sarvam AI Configuration  
- **TTS Model**: `bulbul:v2` for natural-sounding speech
- **Voice Options**: Multiple Indian language voices available
- **Sample Rate**: 16kHz for optimal quality

### Attendee Integration
- **Meeting Join**: Automated bot deployment to video calls
- **WebSocket Tunnel**: Real-time audio streaming
- **Context Management**: Conversation memory and history

## Architecture

```
Browser ←→ WebSocket ←→ Pipecat Pipeline
                          ├── Groq STT (Speech → Text)
                          ├── Groq LLM (Text Processing)
                          ├── Sarvam TTS (Text → Speech)
                          └── Memory Service (Context)
```

## Usage

1. **Start the Server**: Run `python main.py`
2. **Open Browser**: Navigate to `http://localhost:8000`
3. **Configure Agent**: Set prompt, greeting, and voice model
4. **Join Meeting**: Provide meeting URL and WebSocket tunnel
5. **Voice Interaction**: The agent will join and start conversing

## WebSocket Protocol

The system uses WebSocket for real-time audio streaming:

- **Endpoint**: `ws://localhost:8000/ws`
- **Input Format**: Raw audio data (16kHz, linear16)
- **Output Format**: Processed audio responses
- **Session Management**: Automatic session tracking and cleanup

## Development

### File Structure
```
├── main.py                 # Main FastAPI application
├── requirements.txt        # Python dependencies
├── env_example.txt        # Environment configuration template
├── public/
│   └── index.html         # Web interface
└── README.md              # This file
```

### Key Components

1. **VoiceAgentPipeline**: Main pipeline orchestrating STT → LLM → TTS
2. **AttendeeMemoryService**: Context and memory management
3. **FastAPIWebsocketTransport**: Real-time communication layer
4. **Pipeline Services**: Groq STT/LLM and Sarvam TTS integration

## Troubleshooting

### Common Issues

1. **Missing API Keys**: Ensure all keys are set in `.env`
2. **WebSocket Connection**: Check firewall and network settings
3. **Audio Quality**: Verify 16kHz sample rate configuration
4. **Memory Usage**: Pipeline automatically manages context history

### Logs

Check application logs for detailed debugging information:
- Service initialization status
- WebSocket connection events  
- Pipeline processing stages
- API response times

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is licensed under the ISC License - see the LICENSE file for details.