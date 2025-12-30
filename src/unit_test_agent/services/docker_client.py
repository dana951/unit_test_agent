"""Docker client service for managing Docker operations."""

from pathlib import Path

import docker
from docker.errors import DockerException
from docker.models.containers import Container
from docker.models.images import Image
from tenacity import (
    retry,
    stop_after_attempt,
    wait_random_exponential,
    retry_if_result
)

from ..logger import get_logger


DOCKER_BASE_URL = "unix:///var/run/docker.sock"

class DockerClient:
    """High-level Docker SDK wrapper with safe lifecycle management."""

    def __init__(self, base_url: str = DOCKER_BASE_URL) -> None:
        self.client = docker.DockerClient(base_url=base_url)
        self.logger = get_logger(__name__)

    # -----------------------
    # Context Manager methods
    # -----------------------
    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.client.close()
    
    # -----------------------
    # Image operations
    # -----------------------
    def build_image(
        self,
        dockerfile: Path,
        *,
        base_image: str,
        buildargs: dict,
        tag: str,
    ) -> Image:
        """
        Build an image from a given Dockerfile.
        Args:
            dockerfile: The path to the Dockerfile.
            base_image: The base image to use for the build.
            buildargs: The build arguments to use for the build.
            tag: The tag to use for the image. Example: "unit-test-base:1234567890"
        Returns:
            The built image.
        Raises:
            DockerException: If the image build fails.
        """
        if not dockerfile.exists():
            raise DockerException(f"Dockerfile not found: {dockerfile}")

        buildargs["BASE_IMAGE"] = base_image
        self.logger.info(f" [DOCKER] Building image '{tag}', with buildargs: {buildargs}")

      
        try:
            image, logs = self.client.images.build(
                path=str(dockerfile.parent),
                dockerfile=dockerfile.name,
                tag=tag,
                buildargs=buildargs,
                rm=True,
                forcerm=True
            )
            image_short_id = image.short_id.split(':')[-1][:12]
            self.logger.info(f" [DOCKER] Image '{tag}' built successfully. Image ID: {image_short_id}")
            self._log_build_output(logs)
        except (DockerException, TypeError) as e:
            raise DockerException(f"Failed to build image '{tag}'. Exception: {str(e)}, Exception type: {type(e).__name__}")

        return image

    def remove_image(self, image_name: str, force: bool = False) -> None:
        try:
            self.logger.info(f"[DOCKER] Removing Image '{image_name}'...")
            self.client.images.remove(image=image_name, force=force)
            self.logger.info(f"[DOCKER] Image '{image_name}' removed successfully.")
        except DockerException as e:
            self.logger.warning(f"[DOCKER] Failed to remove image '{image_name}'. Exception: {str(e)}, Exception type: {type(e).__name__}")        

    # -----------------------
    # Container operations
    # -----------------------
    def run_container(
        self,
        *,
        image: str,
        container_name: str,
        volumes: dict[str, dict[str, str]] = None,
        detach: bool = True,
        remove: bool = False,
        **kwargs
    ) -> Container | bytes:
        """
        Run container from image.

        Returns:
            Container object if detach is True, otherwise bytes.
        """
        self.logger.info(f"[DOCKER] Running docker container '{container_name}' from image '{image}'")

        try:
            container = self.client.containers.run(
                image=image,
                name=container_name,
                volumes=volumes if volumes else {},
                detach=detach,
                remove=remove,  # --rm semantics
                **kwargs
            )
    
            self.logger.info(f"[DOCKER] Waiting for container '{container_name}' to be running...")
            self._wait_for_container_running(container)
            self.logger.info(f"[DOCKER] Container '{container_name}' running successfully")
        except (DockerException, TypeError) as e:
            raise DockerException(f"Failed to run container '{container_name}'. Exception: {str(e)}, Exception type: {type(e).__name__}")
        
        return container

    def commit_container(self, container: Container, image_name: str) -> dict:
        """Commit a container to an image.
        Args:
            container: The container to commit.
            image_name: The name of the image to commit to.
        Returns:
            The committed image ID.
        """
        self.logger.info(f"[DOCKER] Committing container '{container.name}' to image '{image_name}'")
        try:
            image = container.commit(repository=image_name)
            image_short_id = image.short_id.split(':')[-1][:12]
            self.logger.info(f"[DOCKER] Container '{container.name}' committed to image '{image_name}' successfully. Image ID: {image_short_id}")
        except DockerException as e:
            raise DockerException(f"Failed to commit container '{container.name}'. Exception: {str(e)}, Exception type: {type(e).__name__}")
        return image.id

    
    def remove_container(self, container_id: str, force: bool = False) -> None:
        """Remove a Docker container.
        Args:
            container_id: The ID of the container to remove.
            force: Whether to force the removal of the container.
        Returns:
            None
        """
        container = None
        try:
            container_short_id = container_id[:12]
            container = self.client.containers.get(container_id)
            image_id = container.image.id

            self.logger.info(f"[DOCKER] Removing container '{container.name}'  [image id: {image_id}], with force set to: {force}...")
            container.remove(force=force)
            self.logger.info(f"[DOCKER] Container '{container.name} removed successfully")
        except DockerException as e:
            self.logger.warning(f"[DOCKER] Failed to remove container '{container.name if container else ''}', ID: '{container_short_id}'. Exception: {str(e)}, Exception type: {type(e).__name__}")


    # -----------------------
    # Wait & logging helpers
    # -----------------------
    def _is_container_running(self, container: Container) -> bool:
        """Checks if a Docker container is running.
        
        Args:
            container: The Docker container to check.
        Returns:
            True if the container is running, False otherwise.
        """
        try:
            container.reload()
            status = container.status
            self.logger.debug(f"Container '{container.name}' status is: {status}")
            return status == "running"
        except DockerException as e:
            raise DockerException(f"Failed to check if container is running. Exception: {str(e)}, Exception type: {type(e).__name__}")
    

    @retry(
        # Use wait_random_exponential for exponential backoff with jitter
        wait=wait_random_exponential(multiplier=1, max=60), 
        # Stop retrying after a certain number of attempts
        stop=stop_after_attempt(5),
        # Retry if the function returns False (meaning container is not running)
        retry=retry_if_result(lambda result: result is False),
        # Reraise the exception if retries fail
        reraise=True 
    )
    def _wait_for_container_running(self, container: Container) -> bool:
        """
        Waits until the specified Docker container is in the 'running' state.
        Uses tenacity for retrying with jittered exponential backoff.
        """
        return self._is_container_running(container)

    def _log_build_output(self, logs) -> None:
        """
        Logs the build output.
        Args:
            logs: The build output.
        """
        for line in logs:
            self.logger.debug(line)
