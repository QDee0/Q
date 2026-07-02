import docker

class QDockerManager:
    def __init__(self):
        self._client = None

    def get_client(self):
        """Lazy initializer for the Docker client. Returns client or raises exception if Docker is offline."""
        if self._client is None:
            try:
                # from_env() automatically resolves Windows named pipes: npipe://./pipe/docker_engine
                self._client = docker.from_env()
                # Test connection
                self._client.ping()
            except Exception as e:
                self._client = None
                raise RuntimeError("Docker Daemon не запущений. Переконайтеся, що Docker Desktop запущено.") from e
        return self._client

    def list_containers(self, show_all=True):
        """Lists all containers with details."""
        try:
            client = self.get_client()
            containers = client.containers.list(all=show_all)
            if not containers:
                return True, "Контейнерів не знайдено."
                
            info = "Локальні контейнери Docker:\n"
            for c in containers:
                info += f"- **{c.name}** (ID: {c.short_id}) | Статус: `{c.status}` | Образ: `{c.image.tags[0] if c.image.tags else 'none'}`\n"
            return True, info
        except Exception as e:
            return False, f"Помилка Docker: {e}"

    def start_container(self, name_or_id):
        """Starts a specified container."""
        try:
            client = self.get_client()
            container = client.containers.get(name_or_id)
            container.start()
            return True, f"Контейнер **{container.name}** успішно запущено."
        except Exception as e:
            return False, f"Не вдалося запустити контейнер: {e}"

    def stop_container(self, name_or_id):
        """Stops a specified container."""
        try:
            client = self.get_client()
            container = client.containers.get(name_or_id)
            container.stop()
            return True, f"Контейнер **{container.name}** успішно зупинено."
        except Exception as e:
            return False, f"Не вдалося зупинити контейнер: {e}"

    def get_container_logs(self, name_or_id, num_lines=40):
        """Fetches the last N lines of logs from a container."""
        try:
            client = self.get_client()
            container = client.containers.get(name_or_id)
            logs_bytes = container.logs(tail=num_lines)
            logs = logs_bytes.decode('utf-8', errors='ignore').strip()
            
            if not logs:
                return True, f"Логи контейнера **{container.name}** порожні."
                
            return True, f"Останні {num_lines} рядків логів контейнера **{container.name}**:\n```\n{logs}\n```"
        except Exception as e:
            return False, f"Не вдалося прочитати логи: {e}"

    def get_container_status(self, name_or_id):
        """Fetches detailed health and status of a container."""
        try:
            client = self.get_client()
            container = client.containers.get(name_or_id)
            state = container.attrs.get('State', {})
            status = state.get('Status', 'unknown')
            running = state.get('Running', False)
            started_at = state.get('StartedAt', '')
            error = state.get('Error', '')
            
            health = "деталі відсутні"
            if 'Health' in container.attrs:
                health = container.attrs['Health'].get('Status', 'unknown')
                
            info = (
                f"Статус контейнера **{container.name}**:\n"
                f"- Статус: `{status}` (Запущений: {running})\n"
                f"- Здоров'я: `{health}`\n"
                f"- Час запуску: `{started_at}`\n"
            )
            if error:
                info += f"- Помилка: `{error}`\n"
                
            return True, info
        except Exception as e:
            return False, f"Не вдалося отримати статус контейнера: {e}"

# Global instance
docker_manager_instance = QDockerManager()
