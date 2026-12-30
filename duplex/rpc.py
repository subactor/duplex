"""Bidirectional gRPC with protobuf BytesValue carrying UTF-8 DSL frames."""

import grpc
from google.protobuf.wrappers_pb2 import BytesValue

from .contract import LIMIT, encode
from .core import stream

NAME = "registry.v1.Dialogue"
PATH = "/" + NAME + "/Exchange"


def serialize(b):
    return BytesValue(value=b).SerializeToString()


def deserialize(b):
    return BytesValue.FromString(b).value


def client(channel):
    return channel.stream_stream(
        PATH, request_serializer=serialize, response_deserializer=deserialize
    )


async def serve(hub, port):
    server = grpc.aio.server(options=[("grpc.max_receive_message_length", LIMIT + 32)])

    async def exchange(it, context):
        async def receive():
            try:
                return await anext(it)
            except StopAsyncIteration:
                raise EOFError from None

        async def send(ev):
            await context.write(encode(ev).encode())

        await stream(hub, receive, send)

    handler = grpc.stream_stream_rpc_method_handler(
        exchange, request_deserializer=deserialize, response_serializer=serialize
    )
    server.add_generic_rpc_handlers(
        (grpc.method_handlers_generic_handler(NAME, {"Exchange": handler}),)
    )
    actual = server.add_insecure_port(f"127.0.0.1:{port}")
    if not actual:
        raise RuntimeError("gRPC bind failed")
    await server.start()
    return server, actual
