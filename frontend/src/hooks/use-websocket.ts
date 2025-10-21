import { useEffect, useRef, useState, useCallback } from 'react';

interface WebSocketMessage {
    type: string;
    document_id?: string;
    status?: string;
    progress?: any;
    timestamp?: string;
    [key: string]: any;
}

export function useWebSocket(url: string | null) {
    const [isConnected, setIsConnected] = useState(false);
    const [lastMessage, setLastMessage] = useState<string | null>(null);
    const [connectionAttempts, setConnectionAttempts] = useState(0);

    const wsRef = useRef<WebSocket | null>(null);
    const reconnectTimeoutRef = useRef<NodeJS.Timeout | null>(null);
    const pingIntervalRef = useRef<NodeJS.Timeout | null>(null);
    const isManualCloseRef = useRef(false);
    const lastMessageTimeRef = useRef<number>(Date.now());

    const maxReconnectAttempts = 10;
    const reconnectDelayBase = 1000; // 1 second

    const connect = useCallback(() => {
        if (!url || wsRef.current?.readyState === WebSocket.CONNECTING) {
            return;
        }

        console.log(`Connecting to WebSocket: ${url} (attempt ${connectionAttempts + 1})`);

        try {
            wsRef.current = new WebSocket(url);

            wsRef.current.onopen = () => {
                console.log('WebSocket connected');
                setIsConnected(true);
                setConnectionAttempts(0);
                lastMessageTimeRef.current = Date.now();

                // Request current progress khi kết nối
                if (wsRef.current?.readyState === WebSocket.OPEN) {
                    wsRef.current.send(JSON.stringify({
                        type: 'request_progress'
                    }));
                }

                // Setup ping interval để detect connection loss
                if (pingIntervalRef.current) {
                    clearInterval(pingIntervalRef.current);
                }
                pingIntervalRef.current = setInterval(() => {
                    const now = Date.now();
                    const timeSinceLastMessage = now - lastMessageTimeRef.current;

                    // Nếu không nhận message trong 45 giây, send ping
                    if (timeSinceLastMessage > 45000 && wsRef.current?.readyState === WebSocket.OPEN) {
                        wsRef.current.send(JSON.stringify({
                            type: 'ping',
                            timestamp: now
                        }));
                    }

                    // Nếu không nhận message trong 90 giây, coi như connection dead
                    if (timeSinceLastMessage > 90000) {
                        console.log('Connection appears dead, forcing reconnect');
                        wsRef.current?.close();
                    }
                }, 15000); // Check mỗi 15 giây
            };

            wsRef.current.onmessage = (event) => {
                lastMessageTimeRef.current = Date.now();

                try {
                    const message = JSON.parse(event.data) as WebSocketMessage;

                    if (message.type === 'ping') {
                        // Respond to server ping
                        if (wsRef.current?.readyState === WebSocket.OPEN) {
                            wsRef.current.send(JSON.stringify({
                                type: 'pong',
                                timestamp: Date.now()
                            }));
                        }
                        return;
                    } else if (message.type === 'pong') {
                        // Server responded to our ping
                        return;
                    } else if (message.type === 'progress_restored' ||
                        message.type === 'progress_update' ||
                        message.type === 'progress_history') {
                        // Progress messages
                        setLastMessage(event.data);
                        return;
                    }

                    // Other messages
                    setLastMessage(event.data);

                } catch (error) {
                    // Non-JSON message (backward compatibility)
                    setLastMessage(event.data);
                }
            };

            wsRef.current.onclose = (event) => {
                console.log(`WebSocket closed: ${event.code} ${event.reason}`);
                setIsConnected(false);

                if (pingIntervalRef.current) {
                    clearInterval(pingIntervalRef.current);
                    pingIntervalRef.current = null;
                }

                // Auto-reconnect nếu không phải manual close
                if (!isManualCloseRef.current && connectionAttempts < maxReconnectAttempts) {
                    const delay = Math.min(
                        reconnectDelayBase * Math.pow(2, connectionAttempts),
                        30000 // Max 30 seconds
                    );

                    console.log(`Reconnecting in ${delay}ms (attempt ${connectionAttempts + 1})`);

                    reconnectTimeoutRef.current = setTimeout(() => {
                        setConnectionAttempts(prev => prev + 1);
                        connect();
                    }, delay);
                } else if (connectionAttempts >= maxReconnectAttempts) {
                    console.error('Max reconnection attempts reached');
                }
            };

            wsRef.current.onerror = (error) => {
                console.error('WebSocket error:', error);
            };

        } catch (error) {
            console.error('Failed to create WebSocket:', error);
            // Retry after delay
            if (connectionAttempts < maxReconnectAttempts) {
                const delay = reconnectDelayBase * (connectionAttempts + 1);
                setTimeout(() => {
                    setConnectionAttempts(prev => prev + 1);
                    connect();
                }, delay);
            }
        }
    }, [url, connectionAttempts]);

    const disconnect = useCallback(() => {
        isManualCloseRef.current = true;

        if (reconnectTimeoutRef.current) {
            clearTimeout(reconnectTimeoutRef.current);
            reconnectTimeoutRef.current = null;
        }

        if (pingIntervalRef.current) {
            clearInterval(pingIntervalRef.current);
            pingIntervalRef.current = null;
        }

        if (wsRef.current) {
            wsRef.current.close();
            wsRef.current = null;
        }

        setIsConnected(false);
        setConnectionAttempts(0);
    }, []);

    const forceReconnect = useCallback(() => {
        isManualCloseRef.current = false;
        setConnectionAttempts(0);
        if (wsRef.current) {
            wsRef.current.close();
        }
        setTimeout(connect, 1000);
    }, [connect]);

    const requestProgress = useCallback(() => {
        if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send(JSON.stringify({
                type: 'request_progress'
            }));
        }
    }, []);

    useEffect(() => {
        if (url) {
            isManualCloseRef.current = false;
            connect();
        }

        return () => {
            disconnect();
        };
    }, [url, connect, disconnect]);

    // Handle page visibility change
    useEffect(() => {
        const handleVisibilityChange = () => {
            if (!document.hidden && url && !isConnected && !isManualCloseRef.current) {
                console.log('Page became visible, attempting reconnect');
                forceReconnect();
            }
        };

        document.addEventListener('visibilitychange', handleVisibilityChange);

        return () => {
            document.removeEventListener('visibilitychange', handleVisibilityChange);
        };
    }, [url, isConnected, forceReconnect]);

    return {
        isConnected,
        lastMessage,
        connectionAttempts,
        forceReconnect,
        requestProgress
    };
}