import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig, createLogger } from 'vite';
import fs from 'fs';
import path from 'path';

// Setup File Logger
const logDir = path.resolve(__dirname, '../logs');
if (!fs.existsSync(logDir)) {
	fs.mkdirSync(logDir, { recursive: true });
}
const logFile = path.join(logDir, 'frontend.log');
const logStream = fs.createWriteStream(logFile, { flags: 'a' });

const customLogger = createLogger();
const originalInfo = customLogger.info;
const originalWarn = customLogger.warn;
const originalError = customLogger.error;

function formatLog(level: string, msg: string, options?: any) {
	const timestamp = new Date().toISOString();
	return `${timestamp} [${level}] ${msg} ${options ? JSON.stringify(options) : ''}\n`;
}

customLogger.info = (msg, options) => {
	originalInfo(msg, options);
	logStream.write(formatLog('INFO', msg, options));
};

customLogger.warn = (msg, options) => {
	originalWarn(msg, options);
	logStream.write(formatLog('WARN', msg, options));
};

customLogger.error = (msg, options) => {
	originalError(msg, options);
	logStream.write(formatLog('ERROR', msg, options));
};

export default defineConfig({
	plugins: [sveltekit()],
	customLogger,
	server: {
		proxy: {
			'/api': {
				target: 'http://localhost:8000',
				changeOrigin: true,
			},
			'/dav': {
				target: 'http://localhost:8000',
				changeOrigin: true,
			}
		}
	}
});

