"""The queries behind the pages of the records in the collection."""

from db_operations import DBStorage


class Collection(DBStorage):
    """What the classes that list records of the collection share: the lists that belong to each."""

    def _add_nested_information(self, lst_items: list) -> list:
        """Adds nested information to collection items.

        This method enriches collection items with related data such as artists, formats,
        genres, and styles, retrieved from the database.

        Args:
            lst_items (list): A list of collection item dictionaries.

        Returns:
            list: The updated list of collection item dictionaries with nested information.
        """
        if not lst_items:
            return []
        str_release_ids = ", ".join([str(i["id_release"]) for i in lst_items])
        dict_artists = self._artists(str_release_ids=str_release_ids)
        dict_formats = self._formats(str_release_ids=str_release_ids)
        dict_genres = self._genres(str_release_ids=str_release_ids)
        dict_styles = self._styles(str_release_ids=str_release_ids)

        # Adding nested information
        for i, item in enumerate(lst_items):
            id_release = item["id_release"]
            if id_release in dict_artists:
                lst_items[i].update({"artists": dict_artists[id_release]})
            if id_release in dict_formats:
                lst_items[i].update({"formats": dict_formats[id_release]})
            if id_release in dict_genres:
                lst_items[i].update({"genres": dict_genres[id_release]})
            if id_release in dict_styles:
                lst_items[i].update({"styles": dict_styles[id_release]})
        return lst_items

    def _artists(self, str_release_ids: str) -> dict:
        """Retrieves artists associated with given release IDs.

        This method retrieves artist information for the specified release IDs, including
        artist ID and name, and organizes the results into a dictionary keyed by release ID.

        Args:
            str_release_ids (str): A comma-separated string of release IDs.

        Returns:
            dict: A dictionary where keys are release IDs and values are lists of artists
                associated with each release.
        """
        sql = f"""
            SELECT
                ra.id_release,
                ra.id_artist,
                a.name_artist,
            FROM collection.main.release_artists ra
            LEFT JOIN collection.main.artist a
            ON a.id_artist = ra.id_artist
            WHERE ra.id_release IN ({str_release_ids})
        """
        lst_results = self.read_sql(sql=sql).to_dicts()
        dict_results = self._dicts_to_dict(key_field="id_release", lst_dicts=lst_results)
        return dict_results

    def _formats(self, str_release_ids: str) -> dict:
        """Retrieves formats associated with given release IDs.

        This method retrieves format information for the specified release IDs
        and organizes the results into a dictionary keyed by release ID.

        Args:
            str_release_ids (str): A comma-separated string of release IDs.

        Returns:
            dict: A dictionary where keys are release IDs and values are lists of
                formats associated with each release.
        """
        sql = f"""
            SELECT
                id_release,
                name_format
            FROM collection.main.release_formats
            WHERE id_release IN ({str_release_ids})
        """
        lst_results = self.read_sql(sql=sql).to_dicts()
        dict_results = self._dicts_to_dict(key_field="id_release", lst_dicts=lst_results)
        return dict_results

    def _genres(self, str_release_ids: str) -> dict:
        """Retrieves genres associated with given release IDs.

        This method retrieves genre information for the specified release IDs
        and organizes the results into a dictionary keyed by release ID.

        Args:
            str_release_ids (str): A comma-separated string of release IDs.

        Returns:
            dict: A dictionary where keys are release IDs and values are lists of
                genres associated with each release.
        """
        sql = f"""
            SELECT
                ci.id_release,
                rg.name_genre
            FROM collection_items ci
            INNER JOIN release_genres rg
            ON rg.id_release = ci.id_release
            WHERE ci.id_release IN ({str_release_ids})
        """
        lst_results = self.read_sql(sql=sql).to_dicts()
        dict_results = self._dicts_to_dict(key_field="id_release", lst_dicts=lst_results)
        return dict_results

    def _styles(self, str_release_ids: str) -> dict:
        """Retrieves styles associated with given release IDs.

        This method retrieves style information for the specified release IDs
        and organizes the results into a dictionary keyed by release ID.

        Args:
            str_release_ids (str): A comma-separated string of release IDs.

        Returns:
            dict: A dictionary where keys are release IDs and values are lists of
                styles associated with each release.
        """
        sql = f"""
            SELECT
                ci.id_release,
                rs.name_style
            FROM collection_items ci
            INNER JOIN release_styles rs
            ON rs.id_release = ci.id_release
            WHERE ci.id_release IN ({str_release_ids})
        """
        lst_results = self.read_sql(sql=sql).to_dicts()
        dict_results = self._dicts_to_dict(key_field="id_release", lst_dicts=lst_results)
        return dict_results
