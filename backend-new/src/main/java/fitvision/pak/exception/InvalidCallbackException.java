package fitvision.pak.exception;

import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.ResponseStatus;

@ResponseStatus(HttpStatus.BAD_REQUEST)
public class InvalidCallbackException extends RuntimeException {
    public InvalidCallbackException(String message) { super(message); }
}
