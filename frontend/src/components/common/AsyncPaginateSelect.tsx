import { AsyncPaginate } from "react-select-async-paginate";
import type { LoadOptions } from "react-select-async-paginate";
import type { GroupBase, MultiValue, SingleValue } from "react-select";

export interface OptionType {
  value: number;
  label: string;
}

interface PageOfItems<TItem> {
  results: TItem[];
  next?: string | null;
}

type Additional = { page: number };

type SelectionProps =
  | {
      isMulti: true;
      value: readonly OptionType[];
      onChange: (options: MultiValue<OptionType>) => void;
    }
  | {
      isMulti?: false;
      value: OptionType | null;
      onChange: (option: SingleValue<OptionType>) => void;
    };

type AsyncPaginateSelectProps<TItem> = SelectionProps & {
  isDisabled?: boolean;
  error?: string;
  placeholder?: string;
  fetcher: (params: { search: string; page: number }) => Promise<PageOfItems<TItem>>;
  mapOption: (item: TItem) => OptionType;
  defaultOptions: OptionType[] | boolean;
  instanceId: string;
};

export function AsyncPaginateSelect<TItem>(
  props: AsyncPaginateSelectProps<TItem>,
) {
  const { isDisabled, error, placeholder, fetcher, mapOption, defaultOptions, instanceId } =
    props;

  const loadOptions: LoadOptions<OptionType, GroupBase<OptionType>, Additional> =
    async (inputValue, _loadedOptions, additional) => {
      const page = additional?.page ?? 1;
      const data = await fetcher({ search: inputValue, page });
      return {
        options: data.results.map(mapOption),
        hasMore: Boolean(data.next),
        additional: { page: page + 1 },
      };
    };

  const shared = {
    loadOptions,
    isClearable: props.isMulti === true,
    placeholder,
    isDisabled,
    instanceId,
    additional: { page: 1 },
    defaultOptions,
  };

  return (
    <div>
      {props.isMulti ? (
        <AsyncPaginate<OptionType, GroupBase<OptionType>, Additional, true>
          {...shared}
          isMulti
          value={props.value}
          onChange={props.onChange}
        />
      ) : (
        <AsyncPaginate<OptionType, GroupBase<OptionType>, Additional, false>
          {...shared}
          value={props.value}
          onChange={props.onChange}
        />
      )}
      {error && <p className="text-sm text-red-500">{error}</p>}
    </div>
  );
}
