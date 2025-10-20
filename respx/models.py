import json as jsonlib
import re
import typing
from functools import partial
from unittest import mock

from httpx.models import URL, AsyncRequest, AsyncResponse, Headers, HeaderTypes

Regex = type(re.compile(""))
Kwargs = typing.Dict[str, typing.Any]
ContentDataTypes = typing.Union[bytes, str, typing.List, typing.Dict, typing.Callable]

istype = lambda t, o: isinstance(o, t)
isregex = partial(istype, Regex)


class ResponseTemplate:

    def __init__(self, status_code: typing.Optional[int]=None, headers:
        typing.Optional[HeaderTypes]=None, content: typing.Optional[
        ContentDataTypes]=None, context: typing.Optional[Kwargs]=None) ->None:
        """TODO: Implement this function"""
        self.status_code = status_code
        self._headers = Headers(headers) if headers is not None else Headers()
        self._content = b""
        if content is not None:
            self.set_content(content)
        self.context = context or {}

    @property
    def headers(self) ->Headers:
        """TODO: Implement this function"""
        return self._headers

    def get_content(self) ->bytes:
        """TODO: Implement this function"""
        return self._content

    def set_content(self, content: ContentDataTypes) ->None:
        """TODO: Implement this function"""
        if isinstance(content, bytes):
            self._content = content
        elif isinstance(content, str):
            self._content = content.encode('utf-8')
        elif content is None:
            self._content = b""
        else:
            # For other types, convert to string first then to bytes
            self._content = str(content).encode('utf-8')
    content = property(get_content, set_content)

    def clone(self, context: typing.Optional[Kwargs]=None
        ) ->'ResponseTemplate':
        """TODO: Implement this function"""
        new_context = self.context.copy()
        if context is not None:
            new_context.update(context)
        
        return ResponseTemplate(
            status_code=self.status_code,
            headers=dict(self._headers.items()) if self._headers else None,
            content=self._content,
            context=new_context
        )


class RequestPattern:
    def __init__(
        self,
        method: typing.Union[str, typing.Callable],
        url: typing.Optional[typing.Union[str, typing.Pattern]],
        response: ResponseTemplate,
        alias: typing.Optional[str] = None,
    ) -> None:
        self._match_func: typing.Optional[typing.Callable] = None

        if callable(method):
            self.method = None
            self.url = None
            self._match_func = method
        else:
            self.method = method
            self.url = url

        self.response = response
        self.alias = alias

        self._stats = mock.MagicMock()

    @property
    def called(self):
        return self._stats.called

    @property
    def calls(self):
        return [
            (request, response) for (request, response), _ in self._stats.call_args_list
        ]

    def __call__(
        self, request: AsyncRequest, response: typing.Optional[AsyncResponse]
    ) -> None:
        self._stats(request, response)

    def match(self, request: AsyncRequest) -> typing.Optional[ResponseTemplate]:
        matches = False
        url_params: Kwargs = {}

        if self._match_func:
            response = self.response.clone(context={"request": request})
            return self._match_func(request, response)

        if self.method == request.method and self.url:
            if isinstance(self.url, str):
                matches = self.url == str(request.url)
            elif isregex(self.url):
                match = self.url.match(str(request.url))
                if match:
                    matches = True
                    url_params = match.groupdict()
            else:
                raise ValueError(
                    "Request url pattern must be str or compiled regex, got {}.".format(
                        type(self.url).__name__
                    )
                )

            if matches:
                return self.response.clone(context={"request": request, **url_params})

        return None


class URLResponse(URL):
    def __init__(self, url: URL, response: ResponseTemplate) -> None:
        self.response = response
        super().__init__(url)

    @property
    def host(self) -> str:
        """
        Returns host (str) with attached pattern match (self)
        """
        hostname = AttachmentString(super().host)
        hostname.attachment = self.response
        return hostname


class AttachmentString(str):
    attachment: typing.Optional[typing.Any] = None
